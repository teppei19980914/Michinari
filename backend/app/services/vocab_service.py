"""単語帳（開発Todo_単語帳_v1.0 要件A）のデッキ/カードCRUD・一括登録・成績集計・
出題選択・判定。AI呼び出しは一切含まない（要件A §0 U2）。

成績（正答数・誤答数・正答率・連続誤答数・最終解答日）は保存せず、`vocab_answer_log`
から都度算出する（開発Todo §0 U6）。複数カード分はまとめて1回のクエリで取得し、
Python側で集計することでN+1を回避する（`compute_card_stats`）。
"""

from __future__ import annotations

import csv
import io
import random
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import question_safety
from app.ai.question_safety import normalize_for_match
from app.constants.app_setting_keys import (
    VOCAB_DECK_MAX_CARDS,
    VOCAB_IMPORT_MAX_ROWS,
    VOCAB_MEANING_MAX_CHARS,
    VOCAB_NOTE_MAX_CHARS,
    VOCAB_SITUATION_BEST_ACTION_MAX_CHARS,
    VOCAB_SITUATION_EXPLANATION_MAX_CHARS,
    VOCAB_SITUATION_HEADING_MAX_CHARS,
    VOCAB_SITUATION_QUESTION_MAX_CHARS,
    VOCAB_SITUATION_TEXT_MAX_CHARS,
    VOCAB_TERM_MAX_CHARS,
    VOCAB_WEAK_ACCURACY_PERCENT,
)
from app.constants.enums import GoalCategory, GoalStatus, VocabCardType, VocabQuizMode
from app.models.base import utcnow
from app.models.goal import Goal
from app.models.vocab import VocabAnswerLog, VocabCard, VocabDeck
from app.services import setting_reader
from app.services.exceptions import (
    NotFoundError,
    ValidationError,
    VocabDeckCardLimitExceededError,
    VocabDeckGoalCategoryError,
    VocabImportTooManyRowsError,
)

#: カタカナ→ひらがな変換表（Unicode符号点のオフセット、「ァ」(U+30A1)〜「ヶ」(U+30F6)が
#: 対応するひらがなへ60移動した位置にある範囲のみ変換する）。
_KATAKANA_START = ord("ァ")
_KATAKANA_END = ord("ヶ")
_KATAKANA_TO_HIRAGANA_OFFSET = ord("ぁ") - ord("ァ")


def normalize_for_vocab_match(text: str) -> str:
    """単語帳の用語照合用に正規化する（`normalize_for_match`に加えてカタカナをひらがなへ
    統一する）。既存の禁止語判定（`question_safety.normalize_for_match`）の挙動は変えず、
    別関数として追加する（利用者プロンプトの明示指示）。
    """
    normalized = normalize_for_match(text)
    return "".join(
        chr(ord(ch) + _KATAKANA_TO_HIRAGANA_OFFSET)
        if _KATAKANA_START <= ord(ch) <= _KATAKANA_END
        else ch
        for ch in normalized
    )


# ---------------------------------------------------------------------------
# デッキCRUD
# ---------------------------------------------------------------------------


def get_deck(session: Session, deck_id: int) -> VocabDeck:
    deck = session.get(VocabDeck, deck_id)
    if deck is None:
        raise NotFoundError("VocabDeck", deck_id)
    return deck


def list_decks_for_goal(session: Session, goal_id: int) -> list[VocabDeck]:
    return list(
        session.scalars(
            select(VocabDeck)
            .where(VocabDeck.goal_id == goal_id)
            .order_by(VocabDeck.display_order, VocabDeck.id)
        ).all()
    )


def last_used_deck_id(session: Session, goal_id: int) -> int | None:
    """その目標で「最後に使った単語帳」（直近にカードを追加したデッキ）のIDを返す
    （開発Todo_単語帳_v1.0 要件D、提案の追加先デッキの初期値、D-D5）。

    「使った」をカード追加のタイミングで解釈し、その目標の全デッキを通じて直近に作成された
    `VocabCard`が属するデッキ（`VocabCard.id`降順で1件）を返す。1件もカードが無い目標は
    `display_order`最小のデッキ（`list_decks_for_goal`の並び順の先頭）を返す。デッキが
    1つも無い場合は`None`を返す。
    """
    deck_ids = [deck.id for deck in list_decks_for_goal(session, goal_id)]
    if not deck_ids:
        return None
    latest_deck_id = session.scalars(
        select(VocabCard.deck_id)
        .where(VocabCard.deck_id.in_(deck_ids))
        .order_by(VocabCard.id.desc())
        .limit(1)
    ).first()
    return latest_deck_id if latest_deck_id is not None else deck_ids[0]


def _next_display_order(session: Session, column, condition) -> int:
    """`column`の最大値+1を返す（0件なら0）。`len(既存件数)`による採番は、中間の行が
    削除された後に既存のdisplay_orderと衝突しうるため使わない（dry-reviewerレビューで
    検出、2026-11-15。`material_service.create_material`と同じ`max+1`方式）。
    """
    current_max = session.query(func.max(column)).filter(condition).scalar()
    return 0 if current_max is None else current_max + 1


def create_deck(session: Session, goal: Goal, *, name: str, description: str | None) -> VocabDeck:
    """単語帳を作成する。対象goalが資格試験（EXAM）以外なら拒否する（開発Todo §0 U1）。"""
    if goal.category != GoalCategory.EXAM:
        raise VocabDeckGoalCategoryError(goal.id)
    next_order = _next_display_order(session, VocabDeck.display_order, VocabDeck.goal_id == goal.id)
    deck = VocabDeck(
        goal_id=goal.id,
        name=name,
        description=description,
        use_in_ai=True,
        display_order=next_order,
    )
    session.add(deck)
    session.flush()
    return deck


def update_deck(
    session: Session,
    deck: VocabDeck,
    *,
    name: str | None = None,
    description: str | None = None,
    use_in_ai: bool | None = None,
) -> VocabDeck:
    if name is not None:
        deck.name = name
    if description is not None:
        deck.description = description
    if use_in_ai is not None:
        deck.use_in_ai = use_in_ai
    session.flush()
    return deck


def delete_deck(session: Session, deck: VocabDeck) -> None:
    session.delete(deck)
    session.flush()


def reorder_decks(session: Session, goal: Goal, ordered_deck_ids: list[int]) -> None:
    """渡された順序でデッキの`display_order`を振り直す。対象の目標に属さないデッキが
    含まれる場合は拒否する（`material_service`のsubject所有関係検証と同じ考え方）。
    """
    decks = list_decks_for_goal(session, goal.id)
    decks_by_id = {deck.id: deck for deck in decks}
    if set(ordered_deck_ids) != set(decks_by_id):
        raise ValidationError("ordered_deck_ids must contain exactly this goal's deck ids")
    for index, deck_id in enumerate(ordered_deck_ids):
        decks_by_id[deck_id].display_order = index
    session.flush()


# ---------------------------------------------------------------------------
# カードCRUD
# ---------------------------------------------------------------------------


def get_card(session: Session, card_id: int) -> VocabCard:
    card = session.get(VocabCard, card_id)
    if card is None:
        raise NotFoundError("VocabCard", card_id)
    return card


def list_cards_for_deck(session: Session, deck_id: int) -> list[VocabCard]:
    return list(
        session.scalars(
            select(VocabCard)
            .where(VocabCard.deck_id == deck_id)
            .order_by(VocabCard.display_order, VocabCard.id)
        ).all()
    )


def count_cards_by_deck(session: Session, deck_ids: list[int]) -> dict[int, int]:
    """複数デッキのカード件数を1回の問い合わせで返す（デッキ一覧表示用、N+1禁止。
    `quiz_service.count_questions_by_theme`と同じ方針、performance-reviewerレビューで
    検出、2026-11-15）。
    """
    if not deck_ids:
        return {}
    rows = session.execute(
        select(VocabCard.deck_id, func.count(VocabCard.id))
        .where(VocabCard.deck_id.in_(deck_ids))
        .group_by(VocabCard.deck_id)
    ).all()
    return dict(rows)


def get_deck_info_for_cards(session: Session, card_ids: list[int]) -> dict[int, tuple[int, str]]:
    """複数カードの単語帳ID・名前を1回の問い合わせで返す（`card_id → (deck_id, deck_name)`）。

    今日の復習（開発Todo_単語帳_v1.0 要件B）が単語帳由来の問題の出所表示・「単語帳で
    確認する」リンクに使う（N+1禁止、`count_cards_by_deck`と同じ方針）。
    """
    if not card_ids:
        return {}
    rows = session.execute(
        select(VocabCard.id, VocabDeck.id, VocabDeck.name)
        .join(VocabDeck, VocabDeck.id == VocabCard.deck_id)
        .where(VocabCard.id.in_(card_ids))
    ).all()
    return {card_id: (deck_id, deck_name) for card_id, deck_id, deck_name in rows}


def _validate_card_fields(
    session: Session,
    card_type: VocabCardType,
    term: str,
    meaning: str,
    *,
    aliases: str | None = None,
    note: str | None = None,
    situation_text: str | None = None,
    question_text: str | None = None,
) -> None:
    """文字数・必須項目の検証を種類ごとに分岐する1か所（開発Todo_単語帳_v1.0 要件F、F-D5）。

    TERM：用語（`term`）・意味（`meaning`）が必須、別名・補足は任意（既存のA〜D挙動）。
    SITUATION：見出し（`term`）・状況（`situation_text`）・最善の対応（`meaning`）が必須、
    問い（`question_text`）・解説（`note`）は任意、別名は使わない（F-U1・F-D4）。
    """
    if card_type == VocabCardType.TERM:
        term_max = setting_reader.get_int(session, VOCAB_TERM_MAX_CHARS)
        meaning_max = setting_reader.get_int(session, VOCAB_MEANING_MAX_CHARS)
        note_max = setting_reader.get_int(session, VOCAB_NOTE_MAX_CHARS)
        if not term.strip():
            raise ValidationError("term must not be empty")
        if len(term) > term_max:
            raise ValidationError(f"term must be {term_max} characters or fewer")
        if not meaning.strip():
            raise ValidationError("meaning must not be empty")
        if len(meaning) > meaning_max:
            raise ValidationError(f"meaning must be {meaning_max} characters or fewer")
        if note is not None and len(note) > note_max:
            raise ValidationError(f"note must be {note_max} characters or fewer")
        return

    # SITUATION
    if aliases:
        raise ValidationError("aliases is not allowed for SITUATION cards")
    heading_max = setting_reader.get_int(session, VOCAB_SITUATION_HEADING_MAX_CHARS)
    situation_max = setting_reader.get_int(session, VOCAB_SITUATION_TEXT_MAX_CHARS)
    question_max = setting_reader.get_int(session, VOCAB_SITUATION_QUESTION_MAX_CHARS)
    best_action_max = setting_reader.get_int(session, VOCAB_SITUATION_BEST_ACTION_MAX_CHARS)
    explanation_max = setting_reader.get_int(session, VOCAB_SITUATION_EXPLANATION_MAX_CHARS)
    if not term.strip():
        raise ValidationError("heading (term) must not be empty")
    if len(term) > heading_max:
        raise ValidationError(f"heading must be {heading_max} characters or fewer")
    if not (situation_text or "").strip():
        raise ValidationError("situation_text must not be empty")
    if len(situation_text or "") > situation_max:
        raise ValidationError(f"situation_text must be {situation_max} characters or fewer")
    if question_text is not None and len(question_text) > question_max:
        raise ValidationError(f"question_text must be {question_max} characters or fewer")
    if not meaning.strip():
        raise ValidationError("best_action (meaning) must not be empty")
    if len(meaning) > best_action_max:
        raise ValidationError(f"best_action must be {best_action_max} characters or fewer")
    if note is not None and len(note) > explanation_max:
        raise ValidationError(f"explanation (note) must be {explanation_max} characters or fewer")


def _ensure_deck_card_capacity(
    session: Session, deck_id: int, *, current_count: int, adding: int
) -> None:
    max_cards = setting_reader.get_int(session, VOCAB_DECK_MAX_CARDS)
    if current_count + adding > max_cards:
        raise VocabDeckCardLimitExceededError(deck_id, max_cards)


def create_card(
    session: Session,
    deck: VocabDeck,
    *,
    card_type: VocabCardType = VocabCardType.TERM,
    term: str,
    meaning: str,
    aliases: str | None = None,
    note: str | None = None,
    situation_text: str | None = None,
    question_text: str | None = None,
) -> VocabCard:
    _validate_card_fields(
        session,
        card_type,
        term,
        meaning,
        aliases=aliases,
        note=note,
        situation_text=situation_text,
        question_text=question_text,
    )
    existing_cards = list_cards_for_deck(session, deck.id)
    _ensure_deck_card_capacity(session, deck.id, current_count=len(existing_cards), adding=1)
    next_order = max((c.display_order for c in existing_cards), default=-1) + 1
    card = VocabCard(
        deck_id=deck.id,
        card_type=card_type,
        term=term,
        meaning=meaning,
        aliases=aliases,
        note=note,
        situation_text=situation_text,
        question_text=question_text,
        is_checked=False,
        display_order=next_order,
    )
    session.add(card)
    session.flush()
    return card


def update_card(
    session: Session,
    card: VocabCard,
    *,
    term: str | None = None,
    meaning: str | None = None,
    aliases: str | None = None,
    note: str | None = None,
    situation_text: str | None = None,
    question_text: str | None = None,
) -> VocabCard:
    """カードを更新する。`card_type`は引数に持たず作成後不変とする（開発Todo_単語帳_v1.0
    要件F F-D2、API層の更新用スキーマにも`card_type`を設けないことで二重に保証する）。
    """
    _validate_card_fields(
        session,
        card.card_type,
        term if term is not None else card.term,
        meaning if meaning is not None else card.meaning,
        aliases=aliases if aliases is not None else card.aliases,
        note=note if note is not None else card.note,
        situation_text=situation_text if situation_text is not None else card.situation_text,
        question_text=question_text if question_text is not None else card.question_text,
    )
    if term is not None:
        card.term = term
    if meaning is not None:
        card.meaning = meaning
    if aliases is not None:
        card.aliases = aliases
    if note is not None:
        card.note = note
    if situation_text is not None:
        card.situation_text = situation_text
    if question_text is not None:
        card.question_text = question_text
    session.flush()
    return card


def vocab_card_content_changed(
    card: VocabCard,
    *,
    term: str | None,
    meaning: str | None,
    aliases: str | None,
    note: str | None = None,
    situation_text: str | None = None,
    question_text: str | None = None,
) -> bool:
    """用語・意味・（カードの種類に応じた項目）のいずれかが実際に変わるかを判定する
    （開発Todo_単語帳_v1.0 要件B、今日の復習の問題削除条件。不具合修正、2026-11-22。
    要件Fでカードの種類ごとに判定対象フィールドを拡張、F-D1想定どおり）。`update_card`で
    値を書き換える**前**に呼ぶこと。比較は保存される値そのものの一致で行い正規化はしない
    （表記の修正も内容の変更とみなす、利用者の明示指示）。`None`は「この項目は更新しない」を
    意味し`update_card`と同じ規約（変更なし扱い）とする。

    TERM：用語・意味・別名のいずれかが変わったとき（既存のB不具合修正どおり、`note`は対象外
    のまま＝TERMの補足はクイズの内容に使われていないため）。
    SITUATION：見出し（term）・状況・問い・最善の対応（meaning）・解説（note）のいずれかが
    変わったとき（F-U5、解説も今日の復習の`explanation`に保存しているため対象に含める）。
    """
    if term is not None and term != card.term:
        return True
    if meaning is not None and meaning != card.meaning:
        return True
    if card.card_type == VocabCardType.TERM:
        if aliases is not None and aliases != card.aliases:
            return True
        return False
    if note is not None and note != card.note:
        return True
    if situation_text is not None and situation_text != card.situation_text:
        return True
    if question_text is not None and question_text != card.question_text:
        return True
    return False


#: 問いが空のときの既定文言（開発Todo_単語帳_v1.0 要件F F-U1）。AI送信・保存データ向けの
#: 日本語定数（F-D9）。画面表示専用の文言（カード編集画面のプレースホルダー等）は別途
#: ロケールファイルに持つ（同じ文字列になるが用途が異なるため統合しない）。
DEFAULT_SITUATION_QUESTION_TEXT = "最善の対応は？"


def resolve_situation_question_text(question_text: str | None) -> str:
    """問いが空のときに既定文言へ差し替える（F-U1）。AI送信（`_format_situation_card_line`）・
    ローカル出題（FLASH_SITUATIONのprompt組み立て）の両方で共有する（DRYの原則）。
    """
    if question_text and question_text.strip():
        return question_text
    return DEFAULT_SITUATION_QUESTION_TEXT


def build_situation_prompt_text(card: VocabCard) -> str:
    """シチュエーションカードの問題文（状況＋空行＋問い、F-U5）を組み立てる。AI生成の
    `quiz_question.question_text`・ローカル出題（FLASH_SITUATIONの`prompt`）の両方で共有する。
    """
    return f"{card.situation_text}\n\n{resolve_situation_question_text(card.question_text)}"


def situation_no_explanation_text(meaning: str) -> str:
    """解説（`note`）が空のときのクイズの`explanation`（開発Todo_単語帳_v1.0 要件F F-U5・
    F-D15）。`quiz_question.explanation`はNOT NULL制約のため空文字を保存できない。
    """
    return f"最善の対応は「{meaning}」です。"


def set_card_checked(session: Session, card: VocabCard, is_checked: bool) -> VocabCard:
    card.is_checked = is_checked
    session.flush()
    return card


def delete_card(session: Session, card: VocabCard) -> None:
    session.delete(card)
    session.flush()


# ---------------------------------------------------------------------------
# 成績集計（都度算出、N+1禁止）
# ---------------------------------------------------------------------------


@dataclass
class VocabCardStats:
    correct_count: int
    incorrect_count: int
    accuracy_percent: float | None
    consecutive_incorrect: int
    last_answered_at: datetime | None


_EMPTY_STATS = VocabCardStats(
    correct_count=0,
    incorrect_count=0,
    accuracy_percent=None,
    consecutive_incorrect=0,
    last_answered_at=None,
)


def _fetch_answer_logs_by_card(
    session: Session, card_ids: list[int]
) -> dict[int, list[tuple[bool, datetime]]]:
    """複数カードの解答履歴（is_correct, answered_at）をカードIDごとにまとめて1回の
    クエリで取得する（N+1禁止）。並び順は`answered_at`に`id`を第2キーとして付与する
    （CODING_RULES.md「タイムスタンプでの並び替え」）。`compute_card_stats`・
    `compute_mastered_card_ids`の両方がこの行取得を共有する（dry-reviewerレビューで
    重複を検出、2026-11-21）。呼び出し元が空リストを渡さないことを前提とする（両関数とも
    呼び出し前に空チェックを行うため、ここでの空チェックは到達しない）。
    """
    rows = session.execute(
        select(VocabAnswerLog.card_id, VocabAnswerLog.is_correct, VocabAnswerLog.answered_at)
        .where(VocabAnswerLog.card_id.in_(card_ids))
        .order_by(VocabAnswerLog.card_id, VocabAnswerLog.answered_at, VocabAnswerLog.id)
    ).all()
    grouped: dict[int, list[tuple[bool, datetime]]] = defaultdict(list)
    for card_id, is_correct, answered_at in rows:
        grouped[card_id].append((is_correct, answered_at))
    return grouped


def _stats_from_answer_logs(
    card_ids: list[int], grouped: dict[int, list[tuple[bool, datetime]]]
) -> dict[int, VocabCardStats]:
    """`_fetch_answer_logs_by_card`で取得済みの解答行から成績を算出する（取得と集計を分離し、
    `compute_card_stats`・`compute_filtered_cards`〈カード一覧・出題開始が共有〉の両方から
    呼べるようにする。performance-reviewerレビューで検出した重複クエリの解消、2026-11-23）。

    SQLiteのウィンドウ関数に依存せず、Python側でカードごとに走査して集計する（移植性・
    可読性を優先、本コードベースにウィンドウ関数の前例が無いため）。
    """
    stats: dict[int, VocabCardStats] = {}
    for card_id in card_ids:
        logs = grouped.get(card_id)
        if not logs:
            stats[card_id] = _EMPTY_STATS
            continue
        correct = sum(1 for is_correct, _ in logs if is_correct)
        incorrect = len(logs) - correct
        streak = 0
        for is_correct, _ in reversed(logs):
            if is_correct:
                break
            streak += 1
        stats[card_id] = VocabCardStats(
            correct_count=correct,
            incorrect_count=incorrect,
            accuracy_percent=correct / len(logs) * 100,
            consecutive_incorrect=streak,
            last_answered_at=logs[-1][1],
        )
    return stats


def compute_card_stats(session: Session, card_ids: list[int]) -> dict[int, VocabCardStats]:
    """複数カードの成績を1回のクエリでまとめて算出する（N+1禁止）。"""
    if not card_ids:
        return {}
    grouped = _fetch_answer_logs_by_card(session, card_ids)
    return _stats_from_answer_logs(card_ids, grouped)


def record_answer(session: Session, card: VocabCard, mode: VocabQuizMode, is_correct: bool) -> None:
    """単語帳の問題集での解答を記録する（今日の復習〈要件B〉の解答はここに記録しない）。"""
    session.add(
        VocabAnswerLog(card_id=card.id, mode=mode, is_correct=is_correct, answered_at=utcnow())
    )
    session.flush()


def existing_vocab_answer_uuids(session: Session) -> set[str]:
    """Web回答取込（`publish_vocab_answer_import_service`）の重複防止用。ローカルに既に
    取り込み済みの`client_answer_uuid`集合を返す（NULLは対象外）。
    """
    return {
        row[0]
        for row in session.execute(
            select(VocabAnswerLog.client_answer_uuid).where(
                VocabAnswerLog.client_answer_uuid.is_not(None)
            )
        ).all()
    }


def record_imported_answer(
    session: Session,
    card: VocabCard,
    is_correct: bool,
    answered_at: datetime,
    client_answer_uuid: str,
) -> None:
    """Web版問題集での回答をワードノートの成績へ取り込む（開発Todo_Web版問題集・
    ガント充実_v1.0 D-7・D-8）。`record_answer`と異なり、解答日時はWeb側の実際の
    回答日時をそのまま使う（取込順＝ローカルでの記録順にしないため）。
    """
    session.add(
        VocabAnswerLog(
            card_id=card.id,
            mode=VocabQuizMode.CHOICE_WEB_PUBLISH,
            is_correct=is_correct,
            answered_at=answered_at,
            client_answer_uuid=client_answer_uuid,
        )
    )
    session.flush()


# ---------------------------------------------------------------------------
# 習得の判定（開発Todo_単語帳_v1.0 要件E、都度算出・N+1禁止）
# ---------------------------------------------------------------------------


@dataclass
class VocabMasteryTotals:
    """目標配下の単語帳全体の習得集計（開発Todo_単語帳_v1.0 要件E E-U1・E-U2）。
    節目判定・道のりマップで共通に使う（DRYの原則）。種類別の内訳（要件F F-D19、
    「用語◯語／場面◯件」の表示用）も同時に持つ。節目の判定は合計（`total_cards`・
    `mastered_cards`）のみを見る（F-U9、既存の判定ロジックは無改修）。
    """

    total_cards: int
    mastered_cards: int
    term_total: int = 0
    term_mastered: int = 0
    situation_total: int = 0
    situation_mastered: int = 0


def _mastered_from_answer_logs(
    grouped: dict[int, list[tuple[bool, datetime]]], mastery_streak: int
) -> set[int]:
    """`_fetch_answer_logs_by_card`で取得済みの解答行から習得済みカードIDを判定する
    （取得と判定を分離する理由は`_stats_from_answer_logs`と同じ、2026-11-23）。"""
    if mastery_streak <= 0:
        return set()
    return {
        card_id
        for card_id, logs in grouped.items()
        if len(logs) >= mastery_streak
        and all(is_correct for is_correct, _ in logs[-mastery_streak:])
    }


def compute_mastered_card_ids(
    session: Session, card_ids: list[int], mastery_streak: int
) -> set[int]:
    """直近`mastery_streak`回の解答がすべて正解のカードIDを返す（開発Todo_単語帳_v1.0
    要件E E-U1）。解答回数が`mastery_streak`未満のカードは含めない。節目判定・道のりマップ・
    単語帳画面（一覧・詳細の表示、絞り込み）で「習得」を判定する唯一の定義（DRYの原則）。
    """
    if not card_ids:
        return set()
    grouped = _fetch_answer_logs_by_card(session, card_ids)
    return _mastered_from_answer_logs(grouped, mastery_streak)


def compute_goal_vocab_mastery(
    session: Session, goal_id: int, mastery_streak: int, deck_ids: list[int] | None = None
) -> VocabMasteryTotals:
    """その目標のすべての単語帳を通じた習得用語数の合計（節目判定・道のりマップ用、
    開発Todo_単語帳_v1.0 要件E E-U1・E-U2）。単語帳が1つも無い目標は`total_cards=0`で返す。

    `deck_ids`は呼び出し元が既にその目標のデッキ一覧を取得済みの場合に渡す（省略時は
    ここで取得する）。道のりマップ（単語帳の有無を先に確認する）での`list_decks_for_goal`
    二重発行を避けるための引数（performance-reviewerレビューで検出、2026-11-21）。
    """
    if deck_ids is None:
        deck_ids = [deck.id for deck in list_decks_for_goal(session, goal_id)]
    if not deck_ids:
        return VocabMasteryTotals(total_cards=0, mastered_cards=0)
    rows = session.execute(
        select(VocabCard.id, VocabCard.card_type).where(VocabCard.deck_id.in_(deck_ids))
    ).all()
    card_type_by_id = dict(rows)
    card_ids = list(card_type_by_id)
    mastered = compute_mastered_card_ids(session, card_ids, mastery_streak)
    term_total = sum(1 for t in card_type_by_id.values() if t == VocabCardType.TERM)
    situation_total = len(card_ids) - term_total
    term_mastered = sum(1 for card_id in mastered if card_type_by_id[card_id] == VocabCardType.TERM)
    situation_mastered = len(mastered) - term_mastered
    return VocabMasteryTotals(
        total_cards=len(card_ids),
        mastered_cards=len(mastered),
        term_total=term_total,
        term_mastered=term_mastered,
        situation_total=situation_total,
        situation_mastered=situation_mastered,
    )


def compute_mastered_card_counts_by_deck(
    session: Session, deck_ids: list[int], mastery_streak: int
) -> dict[int, int]:
    """複数デッキの習得済みカード数を1回の問い合わせでまとめて返す（デッキ一覧・詳細の
    表示用、N+1禁止。開発Todo_単語帳_v1.0 要件E E-U6。`compute_mastered_card_ids`〈唯一の
    習得判定〉を共有するだけで、判定ロジック自体は再実装しない）。
    """
    if not deck_ids:
        return {}
    rows = session.execute(
        select(VocabCard.id, VocabCard.deck_id).where(VocabCard.deck_id.in_(deck_ids))
    ).all()
    deck_id_by_card_id = dict(rows)
    mastered_card_ids = compute_mastered_card_ids(session, list(deck_id_by_card_id), mastery_streak)
    counts: dict[int, int] = defaultdict(int)
    for card_id in mastered_card_ids:
        counts[deck_id_by_card_id[card_id]] += 1
    return dict(counts)


def deck_vocab_mastery_totals(
    session: Session, deck_ids: list[int], mastery_streak: int
) -> dict[int, VocabMasteryTotals]:
    """複数デッキそれぞれの種類別内訳（`VocabMasteryTotals`）を1回の問い合わせでまとめて
    返す（開発Todo_単語帳_v1.0 要件F F-D19、単語帳一覧・詳細の「用語◯語／場面◯件」表示用、
    N+1禁止）。デッキにカードが1枚も無ければ`VocabMasteryTotals(0, 0)`を返す（既存の
    `count_cards_by_deck`等と同じ「無ければキー自体が無い」規約を呼び出し元で補う）。
    """
    if not deck_ids:
        return {}
    rows = session.execute(
        select(VocabCard.id, VocabCard.deck_id, VocabCard.card_type).where(
            VocabCard.deck_id.in_(deck_ids)
        )
    ).all()
    card_ids = [row[0] for row in rows]
    mastered_card_ids = compute_mastered_card_ids(session, card_ids, mastery_streak)
    totals_by_deck: dict[int, VocabMasteryTotals] = {}
    for card_id, deck_id, card_type in rows:
        totals = totals_by_deck.setdefault(
            deck_id, VocabMasteryTotals(total_cards=0, mastered_cards=0)
        )
        is_mastered = card_id in mastered_card_ids
        if card_type == VocabCardType.TERM:
            totals.term_total += 1
            totals.term_mastered += 1 if is_mastered else 0
        else:
            totals.situation_total += 1
            totals.situation_mastered += 1 if is_mastered else 0
        totals.total_cards += 1
        totals.mastered_cards += 1 if is_mastered else 0
    return totals_by_deck


# ---------------------------------------------------------------------------
# 一括登録（貼り付け）・エクスポート
# ---------------------------------------------------------------------------


@dataclass
class VocabImportRow:
    line_number: int
    term: str
    meaning: str
    aliases: str | None
    note: str | None
    #: シチュエーションカード専用（開発Todo_単語帳_v1.0 要件F）。TERMでは常にNone。
    situation_text: str | None = None
    question_text: str | None = None
    #: 上書き確定の対象（既存カードのID）。`None`なら新規作成（開発Todo_単語帳_v1.0
    #: 要件F追補、一括登録の重複上書き）。`parse_bulk_import`は`VocabImportDuplicate`を
    #: 経由して別途返すため、このフィールドへは`confirm_bulk_import`の呼び出し側
    #: （API層）が利用者の確定操作をもとに設定する。
    existing_card_id: int | None = None
    #: この行の種類（開発Todo_単語帳_一括操作拡張_v1.0追補、R-224の統一フォーマット再取込み）。
    #: `None`なら呼び出し側（`parse_bulk_import`・`confirm_bulk_import`）が一括指定の
    #: `card_type`（未指定ならTERM）で補う。種類混在の統一フォーマット取込み時のみ、
    #: 行ごとにここへ確定値（TERM/SITUATION）を設定する。
    card_type: VocabCardType | None = None


@dataclass
class VocabImportError:
    line_number: int
    reason: str


@dataclass
class VocabImportDuplicate:
    """既存カードと用語/見出しが一致した行（一括登録の重複上書き、開発Todo_単語帳_v1.0
    要件F追補）。差分表示・上書き確定の両方に使うため、新データ（`new_row`）と既存カード
    （`existing_card`）の両方を保持する。"""

    line_number: int
    existing_card: VocabCard
    new_row: VocabImportRow


@dataclass
class VocabImportPreview:
    rows: list[VocabImportRow]
    errors: list[VocabImportError]
    duplicate_line_numbers: list[int]
    #: 既存カードと一致した行のみ（上書き確定の対象候補、開発Todo_単語帳_v1.0 要件F追補）。
    #: 取り込みファイル内だけで重複する行（既存カードに一致しない）は上書き対象を特定できない
    #: ため含めない（`duplicate_line_numbers`には引き続き含まれる、先勝ちで除外する既存挙動）。
    duplicates: list[VocabImportDuplicate]


@dataclass
class VocabBulkImportResult:
    created_count: int
    updated_count: int
    #: 内容が実際に変わった上書き対象カードのID（開発Todo_単語帳_v1.0 要件F追補）。呼び出し元
    #: （API層）がこのIDに対してのみ`quiz_service.delete_questions_for_vocab_cards`を呼び、
    #: 古い内容のまま今日の復習の問題が残り続けないようにする（単体編集の既存挙動と同じ、
    #: サービス層はAI/クイズ非依存に保つため削除処理自体はAPI層が行う）。
    changed_card_ids: list[int]


def _parse_import_aliases(raw: str) -> str | None:
    """一括登録の別名欄（`|`区切り、利用者プロンプトの明示指示）を、保存形式（改行区切り、
    `judge_typed_answer`が`splitlines()`で読む形式）へ変換する。変換を忘れると、一括登録した
    別名が入力式の判定で1本の文字列としてしか一致しなくなる（横展開チェックで検出）。
    """
    aliases = [part.strip() for part in raw.split("|") if part.strip()]
    return "\n".join(aliases) if aliases else None


def _read_import_records(text: str) -> list[list[str]]:
    """貼り付け全体を`csv`モジュールで1回読み、空レコード（全項目が空文字列）を除いた
    レコード（フィールドのリスト）の一覧を返す（開発Todo_単語帳_v1.0 要件F F-D17）。

    区切りはタブを含むかどうかを貼り付け全体で1回だけ判定する（タブ優先、利用者プロンプトの
    明示指示）。1行ずつではなく`io.StringIO`越しに全体を渡すことで、引用符で囲まれたセル内の
    改行をRFC4180準拠で1項目として読める（改行を含まない既存の入力では、1レコード＝1物理行
    のまま変わらないため、既存の用語取り込みの挙動・テストに影響しない）。正規表現の連鎖は
    行わない（ReDoS対策、既存方針を継続）。
    """
    delimiter = "\t" if "\t" in text else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    return [record for record in reader if any(field.strip() for field in record)]


def _parse_term_import_row(
    session: Session, line_number: int, fields: list[str]
) -> VocabImportRow | VocabImportError:
    """用語カードの一括登録1レコード分を解析する（列：用語・意味・別名（任意）・補足（任意））。"""
    term_max = setting_reader.get_int(session, VOCAB_TERM_MAX_CHARS)
    meaning_max = setting_reader.get_int(session, VOCAB_MEANING_MAX_CHARS)
    term = fields[0].strip() if len(fields) > 0 else ""
    meaning = fields[1].strip() if len(fields) > 1 else ""
    aliases = _parse_import_aliases(fields[2]) if len(fields) > 2 else None
    note = fields[3].strip() if len(fields) > 3 and fields[3].strip() else None
    if not term:
        return VocabImportError(line_number, "term is empty")
    if not meaning:
        return VocabImportError(line_number, "meaning is empty")
    if len(term) > term_max:
        return VocabImportError(line_number, f"term exceeds {term_max} characters")
    if len(meaning) > meaning_max:
        return VocabImportError(line_number, f"meaning exceeds {meaning_max} characters")
    return VocabImportRow(line_number, term, meaning, aliases, note, card_type=VocabCardType.TERM)


def _parse_situation_import_row(
    session: Session, line_number: int, fields: list[str]
) -> VocabImportRow | VocabImportError:
    """シチュエーションカードの一括登録1レコード分を解析する（開発Todo_単語帳_v1.0 要件F
    F-U8。列：見出し・状況・問い（任意）・最善の対応・解説（任意））。
    """
    heading_max = setting_reader.get_int(session, VOCAB_SITUATION_HEADING_MAX_CHARS)
    situation_max = setting_reader.get_int(session, VOCAB_SITUATION_TEXT_MAX_CHARS)
    question_max = setting_reader.get_int(session, VOCAB_SITUATION_QUESTION_MAX_CHARS)
    best_action_max = setting_reader.get_int(session, VOCAB_SITUATION_BEST_ACTION_MAX_CHARS)
    explanation_max = setting_reader.get_int(session, VOCAB_SITUATION_EXPLANATION_MAX_CHARS)
    heading = fields[0].strip() if len(fields) > 0 else ""
    situation_text = fields[1].strip() if len(fields) > 1 else ""
    question_text = fields[2].strip() if len(fields) > 2 and fields[2].strip() else None
    best_action = fields[3].strip() if len(fields) > 3 else ""
    explanation = fields[4].strip() if len(fields) > 4 and fields[4].strip() else None
    if not heading:
        return VocabImportError(line_number, "heading is empty")
    if not situation_text:
        return VocabImportError(line_number, "situation_text is empty")
    if not best_action:
        return VocabImportError(line_number, "best_action is empty")
    if len(heading) > heading_max:
        return VocabImportError(line_number, f"heading exceeds {heading_max} characters")
    if len(situation_text) > situation_max:
        return VocabImportError(line_number, f"situation_text exceeds {situation_max} characters")
    if question_text is not None and len(question_text) > question_max:
        return VocabImportError(line_number, f"question_text exceeds {question_max} characters")
    if len(best_action) > best_action_max:
        return VocabImportError(line_number, f"best_action exceeds {best_action_max} characters")
    if explanation is not None and len(explanation) > explanation_max:
        return VocabImportError(line_number, f"explanation exceeds {explanation_max} characters")
    return VocabImportRow(
        line_number,
        term=heading,
        meaning=best_action,
        aliases=None,
        note=explanation,
        situation_text=situation_text,
        question_text=question_text,
        card_type=VocabCardType.SITUATION,
    )


#: 一括エクスポート（`vocabExport.ts`の`buildVocabExportCsv`）の列構成（種類・用語・意味・
#: 別名・補足・状況・問い、計7列）における状況列のインデックス（開発Todo_単語帳_一括操作
#: 拡張_v1.0追補、R-224）。
_COMBINED_FORMAT_FIELD_COUNT = 7
_COMBINED_SITUATION_TEXT_INDEX = 5


def _parse_combined_import_row(
    session: Session, line_number: int, fields: list[str]
) -> VocabImportRow | VocabImportError:
    """一括エクスポートの統一フォーマット（種類・用語・意味・別名（任意）・補足（任意）・
    状況・問い（任意）の7列、`vocabExport.ts`の`buildVocabExportCsv`と同じ列構成）の1レコードを
    解析する（開発Todo_単語帳_一括操作拡張_v1.0追補、R-224。エクスポート→編集→再取込みを
    更新手段として機能させるための対応）。

    種類列は表示用のロケール依存文字列（「用語」「シチュエーション」等）のため、列の値では
    なく「状況」列（シチュエーションカードのみ必須）の有無という構造的な手がかりで行ごとに
    用語/シチュエーションを判定する。列を並び替えたうえで既存の`_parse_term_import_row`・
    `_parse_situation_import_row`へ委譲し、判定・検証ロジック自体は重複させない
    （CODING_RULES.md①DRYの原則）。
    """

    def _field(index: int) -> str:
        return fields[index] if len(fields) > index else ""

    if _field(_COMBINED_SITUATION_TEXT_INDEX).strip():
        situation_fields = [
            _field(1),  # 用語列 → 見出し
            _field(_COMBINED_SITUATION_TEXT_INDEX),  # 状況列
            _field(6),  # 問い列（任意）
            _field(2),  # 意味列 → 最善の対応
            _field(4),  # 補足列 → 解説（任意）
        ]
        return _parse_situation_import_row(session, line_number, situation_fields)

    term_fields = [_field(1), _field(2), _field(3), _field(4)]
    return _parse_term_import_row(session, line_number, term_fields)


def parse_bulk_import(
    session: Session,
    deck: VocabDeck,
    text: str,
    *,
    card_type: VocabCardType | None = VocabCardType.TERM,
) -> VocabImportPreview:
    """貼り付けテキストを解析し、取り込み前のプレビューを返す。

    TERM：列は「用語・意味・別名（任意、`|`区切り）・補足（任意）」。SITUATION：列は
    「見出し・状況・問い（任意）・最善の対応・解説（任意）」（開発Todo_単語帳_v1.0 要件F
    F-U8）。`card_type`を省略（`None`）すると、一括エクスポート済みの統一フォーマット
    （種類列付き7列、R-224）として種類混在のまま取り込める。列数（7）と状況列の有無で
    行ごとに種類を判定する（`_parse_combined_import_row`）。重複判定は種類＋用語/見出しの
    組で行う（TERMとSITUATIONで用語/見出しが一致しても別物として扱う）。
    """
    import_max_rows = setting_reader.get_int(session, VOCAB_IMPORT_MAX_ROWS)
    records = _read_import_records(text)
    if len(records) > import_max_rows:
        raise VocabImportTooManyRowsError(len(records), import_max_rows)

    rows: list[VocabImportRow] = []
    errors: list[VocabImportError] = []
    for line_number, fields in enumerate(records, start=1):
        if card_type is None:
            parsed = _parse_combined_import_row(session, line_number, fields)
        elif card_type == VocabCardType.TERM:
            parsed = _parse_term_import_row(session, line_number, fields)
        else:
            parsed = _parse_situation_import_row(session, line_number, fields)
        if isinstance(parsed, VocabImportError):
            errors.append(parsed)
        else:
            rows.append(parsed)

    existing_cards_by_key = {
        (card.card_type, normalize_for_vocab_match(card.term)): card
        for card in list_cards_for_deck(session, deck.id)
    }
    seen_keys: set[tuple[VocabCardType, str]] = set()
    duplicate_line_numbers: list[int] = []
    duplicates: list[VocabImportDuplicate] = []
    deduped_rows: list[VocabImportRow] = []
    for row in rows:
        row_type = row.card_type if row.card_type is not None else (card_type or VocabCardType.TERM)
        key = (row_type, normalize_for_vocab_match(row.term))
        existing_card = existing_cards_by_key.get(key)
        if existing_card is not None:
            duplicate_line_numbers.append(row.line_number)
            duplicates.append(VocabImportDuplicate(row.line_number, existing_card, row))
            continue
        if key in seen_keys:
            duplicate_line_numbers.append(row.line_number)
            continue
        seen_keys.add(key)
        deduped_rows.append(row)

    return VocabImportPreview(deduped_rows, errors, duplicate_line_numbers, duplicates)


def _resolve_row_card_type(row: VocabImportRow, card_type: VocabCardType | None) -> VocabCardType:
    """行ごとの種類を解決する：行自身の`card_type`を優先し、無ければ一括指定の`card_type`
    （それも無ければTERM）を使う（開発Todo_単語帳_一括操作拡張_v1.0追補、R-224。種類混在の
    統一フォーマット取込みでは行ごとに`card_type`が確定済みのため一括指定は使われない）。
    """
    if row.card_type is not None:
        return row.card_type
    return card_type if card_type is not None else VocabCardType.TERM


def confirm_bulk_import(
    session: Session,
    deck: VocabDeck,
    rows: list[VocabImportRow],
    *,
    card_type: VocabCardType | None = None,
) -> VocabBulkImportResult:
    """プレビューで確定した行をカードとして登録する。`row.existing_card_id`が設定されている
    行は新規作成ではなく、その既存カードを全項目（一致キーである用語/見出し欄も含む）新データで
    上書きする（開発Todo_単語帳_v1.0 要件F追補、重複時の上書き確認。利用者の明示指示により
    一致キー自体の表記ゆれも上書き対象に含める）。重複・エラー行は呼び出し側
    （`parse_bulk_import`の結果）で既に除かれている前提だが、`parse_bulk_import`を経由せず
    このAPIへ直接送られた行も想定し、行数・文字数はここでも再検証する（信頼境界を
    クライアントで止めない。injection-reviewerレビューで検出、2026-11-15）。

    各行の種類は`_resolve_row_card_type`で解決する（行自身の`card_type`を優先、無ければ
    この関数の`card_type`引数、それも無ければTERM。既存A〜Dの挙動を保ったまま、種類混在の
    統一フォーマット取込み〈R-224〉にも対応する）。

    `existing_card_id`は対象デッキに属し、かつ`card_type`が一致するカードのIDであることを
    検証する（他デッキ/他種類のカードを紛れ込ませて上書きできてしまうIDORを防ぐ、
    /threat-model Tampering対策）。
    """
    import_max_rows = setting_reader.get_int(session, VOCAB_IMPORT_MAX_ROWS)
    if len(rows) > import_max_rows:
        raise VocabImportTooManyRowsError(len(rows), import_max_rows)
    for row in rows:
        _validate_card_fields(
            session,
            _resolve_row_card_type(row, card_type),
            row.term,
            row.meaning,
            aliases=row.aliases,
            note=row.note,
            situation_text=row.situation_text,
            question_text=row.question_text,
        )
    existing_cards = list_cards_for_deck(session, deck.id)
    existing_cards_by_id = {card.id: card for card in existing_cards}
    create_rows = [row for row in rows if row.existing_card_id is None]
    update_rows = [row for row in rows if row.existing_card_id is not None]
    _ensure_deck_card_capacity(
        session, deck.id, current_count=len(existing_cards), adding=len(create_rows)
    )

    changed_card_ids: list[int] = []
    for row in update_rows:
        target = existing_cards_by_id.get(row.existing_card_id)
        if target is None or target.card_type != _resolve_row_card_type(row, card_type):
            raise NotFoundError("VocabCard", row.existing_card_id)
        if vocab_card_content_changed(
            target,
            term=row.term,
            meaning=row.meaning,
            aliases=row.aliases,
            note=row.note,
            situation_text=row.situation_text,
            question_text=row.question_text,
        ):
            changed_card_ids.append(target.id)
        update_card(
            session,
            target,
            term=row.term,
            meaning=row.meaning,
            aliases=row.aliases,
            note=row.note,
            situation_text=row.situation_text,
            question_text=row.question_text,
        )

    next_order = max((c.display_order for c in existing_cards), default=-1) + 1
    for offset, row in enumerate(create_rows):
        session.add(
            VocabCard(
                deck_id=deck.id,
                card_type=_resolve_row_card_type(row, card_type),
                term=row.term,
                meaning=row.meaning,
                aliases=row.aliases,
                note=row.note,
                situation_text=row.situation_text,
                question_text=row.question_text,
                is_checked=False,
                display_order=next_order + offset,
            )
        )
    session.flush()
    return VocabBulkImportResult(
        created_count=len(create_rows),
        updated_count=len(update_rows),
        changed_card_ids=changed_card_ids,
    )


def delete_cards(session: Session, deck: VocabDeck, card_ids: list[int]) -> int:
    """指定したカードをまとめて物理削除する（一括削除、開発Todo_単語帳_v1.0 要件F追補）。

    1回の問い合わせでまとめて取得してから削除する（N+1禁止、`count_cards_by_deck`等と同じ
    方針）。カード自体を削除すればDB側の`ondelete=CASCADE`（`quiz_question`・
    `quiz_answer_log`）で紐づく復習問題・解答履歴も連動して消える。`card_ids`に対象デッキに
    属さないIDが含まれる場合は拒否する（他デッキのカードを紛れ込ませて消せてしまうIDORを
    防ぐ、/threat-model Tampering対策）。
    """
    if not card_ids:
        raise ValidationError("card_ids must not be empty")
    unique_ids = set(card_ids)
    cards = list(
        session.scalars(
            select(VocabCard).where(VocabCard.id.in_(unique_ids), VocabCard.deck_id == deck.id)
        ).all()
    )
    if len(cards) != len(unique_ids):
        raise NotFoundError("VocabCard", sorted(unique_ids))
    for card in cards:
        session.delete(card)
    session.flush()
    return len(cards)


# ---------------------------------------------------------------------------
# 出題選択・判定
# ---------------------------------------------------------------------------


def is_weak_card(stats: VocabCardStats, weak_accuracy_percent: float) -> bool:
    return stats.accuracy_percent is not None and stats.accuracy_percent < weak_accuracy_percent


def filter_cards_by_type(cards: list[VocabCard], card_type_filter: str) -> list[VocabCard]:
    """出題開始時の「カードの種類」絞り込み（ALL/TERM/SITUATION、開発Todo_単語帳_v1.0
    要件F F-U3・F-D25）。成績に基づく絞り込み（`filter_cards`）とは独立した軸のため別関数
    とする。
    """
    if card_type_filter == "ALL":
        return cards
    if card_type_filter == "TERM":
        return [card for card in cards if card.card_type == VocabCardType.TERM]
    if card_type_filter == "SITUATION":
        return [card for card in cards if card.card_type == VocabCardType.SITUATION]
    raise ValidationError(f"Unknown card_type: {card_type_filter}")


def filter_cards(
    cards: list[VocabCard],
    stats_by_card: dict[int, VocabCardStats],
    *,
    filter_key: str,
    weak_accuracy_percent: float,
    mastered_card_ids: frozenset[int],
) -> list[VocabCard]:
    """絞り込み（全件／チェック付きのみ／一度でも間違えた／連続して間違えている／苦手／
    未解答／未習得）を適用する。`mastered_card_ids`は`UNMASTERED`（開発Todo_単語帳_v1.0
    要件E E-U6）のときのみ使う（`vocab_service.compute_mastered_card_ids`の結果）が、呼び出し
    漏れを型・テストで検知できるよう既定値を持たない必須引数とする（不具合修正、2026-11-22。
    出題開始API`start_vocab_quiz_session`が本引数を渡さず、カード一覧では効く「未習得」
    絞り込みが出題には効かない不具合があったため）。
    """
    if filter_key == "ALL":
        return cards
    if filter_key == "CHECKED":
        return [card for card in cards if card.is_checked]
    if filter_key == "EVER_WRONG":
        return [card for card in cards if stats_by_card[card.id].incorrect_count > 0]
    if filter_key == "CONSECUTIVE_WRONG":
        return [card for card in cards if stats_by_card[card.id].consecutive_incorrect >= 1]
    if filter_key == "WEAK":
        return [
            card for card in cards if is_weak_card(stats_by_card[card.id], weak_accuracy_percent)
        ]
    if filter_key == "UNMASTERED":
        return [card for card in cards if card.id not in mastered_card_ids]
    if filter_key == "UNANSWERED":
        return [
            card
            for card in cards
            if stats_by_card[card.id].correct_count + stats_by_card[card.id].incorrect_count == 0
        ]
    raise ValidationError(f"Unknown filter: {filter_key}")


def compute_filtered_cards(
    session: Session, cards: list[VocabCard], *, filter_key: str, mastery_streak: int
) -> tuple[list[VocabCard], dict[int, VocabCardStats], frozenset[int]]:
    """カード一覧（`list_vocab_cards`）・出題開始（`start_vocab_quiz_session`）の両方が
    必要とする「成績・習得判定の算出→絞り込み」をまとめる（dry-reviewerレビューで検出した
    API層の重複の解消、2026-11-23）。成績（`compute_card_stats`）と習得判定
    （`compute_mastered_card_ids`）を個別に呼ぶと、同じカードID集合に対して解答ログの取得
    （`_fetch_answer_logs_by_card`）が2回発行されるため、ここで1回に統合する
    （performance-reviewerレビューで検出した重複クエリの解消）。

    戻り値は(絞り込み後のカード, 全カードの成績辞書, 習得済みカードIDの集合)。並び替え
    （カード一覧のみ必要）は呼び出し元に任せる。
    """
    card_ids = [card.id for card in cards]
    if card_ids:
        grouped = _fetch_answer_logs_by_card(session, card_ids)
    else:
        grouped = {}
    stats_by_card = _stats_from_answer_logs(card_ids, grouped)
    mastered_card_ids = frozenset(_mastered_from_answer_logs(grouped, mastery_streak))
    weak_accuracy_percent = setting_reader.get_int(session, VOCAB_WEAK_ACCURACY_PERCENT)
    filtered = filter_cards(
        cards,
        stats_by_card,
        filter_key=filter_key,
        weak_accuracy_percent=weak_accuracy_percent,
        mastered_card_ids=mastered_card_ids,
    )
    return filtered, stats_by_card, mastered_card_ids


def sort_cards(
    cards: list[VocabCard], stats_by_card: dict[int, VocabCardStats], *, sort_key: str
) -> list[VocabCard]:
    """並び順（登録順／正答率の低い順／誤答数の多い順／連続誤答数の多い順）を適用する。"""
    if sort_key == "REGISTERED":
        return sorted(cards, key=lambda card: (card.display_order, card.id))
    if sort_key == "ACCURACY_ASC":
        # 未解答（正答率なし）は末尾へ（苦手かどうか判定できないため、低い順の先頭には置かない）。
        return sorted(
            cards,
            key=lambda card: (
                stats_by_card[card.id].accuracy_percent is None,
                stats_by_card[card.id].accuracy_percent or 0,
            ),
        )
    if sort_key == "INCORRECT_COUNT_DESC":
        return sorted(cards, key=lambda card: -stats_by_card[card.id].incorrect_count)
    if sort_key == "CONSECUTIVE_WRONG_DESC":
        return sorted(cards, key=lambda card: -stats_by_card[card.id].consecutive_incorrect)
    raise ValidationError(f"Unknown sort: {sort_key}")


def select_session_cards(
    cards: list[VocabCard],
    stats_by_card: dict[int, VocabCardStats],
    *,
    order_key: str,
    question_count: int,
    rng: random.Random | None = None,
) -> list[VocabCard]:
    """出題セッション用の並び順（ランダム／苦手順／登録順）を適用し、問題数で切り詰める。"""
    rng = rng or random.Random()
    if order_key == "RANDOM":
        shuffled = list(cards)
        rng.shuffle(shuffled)
        ordered = shuffled
    elif order_key == "WEAK_ORDER":
        ordered = sorted(
            cards,
            key=lambda card: (
                -stats_by_card[card.id].consecutive_incorrect,
                stats_by_card[card.id].accuracy_percent
                if stats_by_card[card.id].accuracy_percent is not None
                else 100.0,
            ),
        )
    elif order_key == "REGISTERED":
        ordered = sorted(cards, key=lambda card: (card.display_order, card.id))
    else:
        raise ValidationError(f"Unknown order: {order_key}")
    return ordered[:question_count]


def judge_typed_answer(card: VocabCard, answer: str) -> bool:
    """入力式（意味→用語）の解答を判定する。用語か別名のいずれかと一致したら正解。"""
    normalized_answer = normalize_for_vocab_match(answer)
    if normalized_answer == normalize_for_vocab_match(card.term):
        return True
    for alias in (card.aliases or "").splitlines():
        if alias.strip() and normalized_answer == normalize_for_vocab_match(alias):
            return True
    return False


def build_choice_option_ids(
    deck_cards: list[VocabCard],
    target_card: VocabCard,
    *,
    field: str,
    rng: random.Random | None = None,
) -> list[int] | None:
    """4択の選択肢カードID（出題カード自身を含む、シャッフル済み）を組み立てる。
    `field`は"term"または"meaning"（表示する欄）。

    同じ単語帳の他カードから、正規化後に出題カードと重複しない3件を選ぶ。足りない場合は
    Noneを返す（呼び出し側はこのカードを出題から外し、除外件数を数える）。
    """
    rng = rng or random.Random()
    target_key = normalize_for_vocab_match(getattr(target_card, field))
    candidates = [
        card
        for card in deck_cards
        if card.id != target_card.id
        and normalize_for_vocab_match(getattr(card, field)) != target_key
    ]
    # 候補内で正規化後に重複する値は1件に絞る（同じ選択肢が2回出るのを防ぐ）。
    unique_candidates: dict[str, VocabCard] = {}
    for card in candidates:
        key = normalize_for_vocab_match(getattr(card, field))
        unique_candidates.setdefault(key, card)
    if len(unique_candidates) < 3:
        return None
    distractors = rng.sample(list(unique_candidates.values()), 3)
    option_cards = [*distractors, target_card]
    rng.shuffle(option_cards)
    return [card.id for card in option_cards]


# ---------------------------------------------------------------------------
# AI連携: 参考用語の組み立て（開発Todo_単語帳_v1.0 要件B B-U6）
# ---------------------------------------------------------------------------

#: 参考用語が無い場合の表示（資格試験以外の目標、対象カードが無い場合）。
NO_GLOSSARY_REFERENCE_TEXT = "（なし）"


def ai_eligible_deck_conditions() -> tuple:
    """AI用途（今日の復習の生成・出題、参考用語の注入）の対象となる単語帳の絞り込み条件
    （`use_in_ai=True`・目標ACTIVE・EXAM限定、B-U1・B-D13）。`VocabDeck`・`Goal`への
    JOINを前提にした`.where(*ai_eligible_deck_conditions())`として使う。

    `quiz_service._due_vocab_questions`（出題クエリ）と
    `vocab_quiz_generation_service._candidate_cards_query`（生成対象クエリ）の両方が
    同一の業務ルールを別々に実装して重複していたため共通化した（dry-reviewerレビューで
    検出、2026-11-17）。
    """
    return (
        VocabDeck.use_in_ai.is_(True),
        Goal.status == GoalStatus.ACTIVE,
        Goal.category == GoalCategory.EXAM,
    )


def split_aliases(card: VocabCard) -> list[str]:
    """別名欄（改行区切り）を、空行を除いたリストで返す（前後の空白を除去済み）。

    カードの表示・AI送信用フォーマット（`build_vocab_match_keys`・`_format_glossary_label`・
    `vocab_quiz_generation_service._format_card_line`）で共通して使う別名の分解処理
    （dry-reviewerレビューで3箇所の重複を検出、2026-11-17）。
    """
    return [alias.strip() for alias in (card.aliases or "").splitlines() if alias.strip()]


def build_vocab_match_keys(card: VocabCard) -> list[str]:
    """カードの用語・別名を正規化したキー一覧（`normalize_for_vocab_match`適用後）。

    参考用語の組み立て（`build_glossary_reference`）・単語帳由来クイズの根拠検証
    （`vocab_quiz_generation_service`、出典カードの用語または別名が問題文・正解の
    選択肢に含まれるかの判定）の両方で使う共通処理（CLAUDE.md DRYの原則）。
    """
    keys = [normalize_for_vocab_match(card.term)]
    keys.extend(normalize_for_vocab_match(alias) for alias in split_aliases(card))
    return [key for key in keys if key]


def flatten_for_single_line(text: str) -> str:
    """AIへ渡す1行形式へ組み込む前に、改行等の行区切り文字を半角空白へ置換する。

    用語・意味に改行が含まれていると、「#カードID 用語／意味」のような1行形式の
    プロンプト構造を崩し、存在しないカードの行を偽装できてしまう（injection-reviewer
    レビューで検出、2026-11-17）。データとしての改行の保存自体は妨げない（表示・入力検証
    では拒否しない）。Unicode制御文字（Cc）・行区切り（Zl）・段落区切り（Zp）が対象。
    """
    return "".join(" " if unicodedata.category(ch) in ("Cc", "Zl", "Zp") else ch for ch in text)


def forbidden_term_search_text(card: VocabCard) -> str:
    """禁止語照合の対象文字列（要件B・Cで共有。要件Fでcard_typeにより分岐、F-D16）。

    TERM：用語・意味・別名を連結（既存どおり）。SITUATION：aliasesが無いため、見出し・
    状況・問い・最善の対応・解説の5項目を連結する（状況・解説の本文にも禁止語が含まれうる
    ため検索対象を広げる）。

    `build_glossary_reference`・`build_glossary_overview`（本モジュール）・
    `vocab_quiz_generation_service._generate_for_cards`の3箇所が同じ組み立てを
    必要とするため、ここへ共通化する（自己レビューで検出した重複、§5.3 #1と同種。
    モジュール外から呼ぶため公開関数とする、`flatten_for_single_line`等と同じ扱い）。
    """
    if card.card_type == VocabCardType.TERM:
        return f"{card.term} {card.meaning} {card.aliases or ''}"
    return (
        f"{card.term} {card.situation_text or ''} {card.question_text or ''} "
        f"{card.meaning} {card.note or ''}"
    )


def _format_glossary_label(card: VocabCard) -> str:
    """「・用語（別名1、別名2）: 意味」の形式（別名が無ければ括弧を省略、B-D11）。
    シチュエーションカードは「・【状況】見出し」の形式（本文は渡さない、F-U7・F-D16）。

    埋め込み先の区切り（`<<<GLOSSARY-{{nonce}}>>>`）を利用者入力から偽造できないよう、
    山括弧を全角化する（`DELIMITER_REPLACEMENTS`、呼び出し元に依存しないデフォルトで
    安全な実装にする。injection-reviewerレビューで検出、2026-11-17）。改行等は1行形式を
    崩すため空白へ変換する（`flatten_for_single_line`）。`build_glossary_reference`
    （要件B）・`build_glossary_overview`（要件C）の両方が同じ書式を使うため共有する
    （自己レビューで検出した重複）。
    """
    term = flatten_for_single_line(card.term).translate(question_safety.DELIMITER_REPLACEMENTS)
    if card.card_type == VocabCardType.SITUATION:
        return f"・【状況】{term}"
    meaning = flatten_for_single_line(card.meaning).translate(
        question_safety.DELIMITER_REPLACEMENTS
    )
    aliases = [
        flatten_for_single_line(alias).translate(question_safety.DELIMITER_REPLACEMENTS)
        for alias in split_aliases(card)
    ]
    if aliases:
        return f"・{term}（{'、'.join(aliases)}）: {meaning}"
    return f"・{term}: {meaning}"


def eligible_glossary_cards(session: Session, goal: Goal) -> list[VocabCard]:
    """参考用語（`build_glossary_reference`）の対象カード一覧を1回のクエリで取得する。

    テーマ由来クイズ生成（`quiz_generation_service.generate_for_theme`）はチャンクごとに
    `build_glossary_reference`を呼ぶため、呼び出し元がこの関数をループの外で1回だけ呼び、
    結果を`build_glossary_reference`の`cards`引数へ渡すことで、チャンク数だけデッキ・
    カード一覧を再取得する重複クエリを避けられる（performance-reviewerレビューで検出、
    2026-11-17）。
    """
    if goal.category != GoalCategory.EXAM:
        return []
    deck_ids = [deck.id for deck in list_decks_for_goal(session, goal.id) if deck.use_in_ai]
    if not deck_ids:
        return []
    return list(
        session.scalars(
            select(VocabCard)
            .where(VocabCard.deck_id.in_(deck_ids))
            .order_by(VocabCard.deck_id, VocabCard.display_order, VocabCard.id)
        ).all()
    )


def build_glossary_reference(
    session: Session,
    goal: Goal,
    texts: list[str],
    *,
    max_chars: int,
    cards: list[VocabCard] | None = None,
    forbidden_keys: list[str] | None = None,
) -> str:
    """参考用語（学習者が単語帳に登録した意味）を、与えられた文章群に用語または別名が
    含まれるカードから組み立てる（B-U6、テーマ由来クイズ生成の{{glossary_reference}}）。

    資格試験以外の目標・対象カードが無い場合は`NO_GLOSSARY_REFERENCE_TEXT`（「（なし）」）
    を返す。禁止語を含むカードは除外する（vocab_quiz_generation_serviceと共通の方針）。
    マッチ対象の文章群（`texts`）・文字数予算（`max_chars`）を引数化し、要件C（日次
    フィードバック・目標相談への注入）でも再利用できる共通関数とする（利用者プロンプトの
    明示指示）。カードの並び順（デッキ表示順→カード表示順）は固定とし、要件Cで異なる
    並び順が必要になった場合はそのとき拡張する（B-D14、スコープの最小化）。

    `cards`・`forbidden_keys`は、呼び出し元がチャンクごとに繰り返し呼ぶ場合に、
    `eligible_glossary_cards`・`question_safety.list_enabled_forbidden_term_keys`の結果を
    ループの外で1回だけ取得して渡すための引数（省略時はこの呼び出しの中で取得する、
    performance-reviewerレビューで検出、2026-11-17）。
    """
    if cards is None:
        cards = eligible_glossary_cards(session, goal)
    if not cards:
        return NO_GLOSSARY_REFERENCE_TEXT
    if forbidden_keys is None:
        forbidden_keys = question_safety.list_enabled_forbidden_term_keys(session)
    normalized_texts = [normalize_for_vocab_match(text) for text in texts]
    lines: list[str] = []
    total_chars = 0
    for card in cards:
        if question_safety.contains_any_forbidden_term(
            forbidden_term_search_text(card), forbidden_keys
        ):
            continue
        if not any(
            key in text for key in build_vocab_match_keys(card) for text in normalized_texts
        ):
            continue
        line = _format_glossary_label(card)
        if lines and total_chars + len(line) > max_chars:
            break
        lines.append(line)
        total_chars += len(line)
    return "\n".join(lines) if lines else NO_GLOSSARY_REFERENCE_TEXT


# ---------------------------------------------------------------------------
# AI連携: 日次フィードバック・目標相談への参考用語の組み立て（開発Todo_単語帳_v1.0 要件C）
# ---------------------------------------------------------------------------

#: 参考用語（build_glossary_overview）が無い場合の表示。build_glossary_reference（要件B）の
#: NO_GLOSSARY_REFERENCE_TEXT（「（なし）」）とは文言・用途が異なるため別の定数とする
#: （利用者が直接読む文章のため分かりやすい文言を使う、C-D9）。
NO_GLOSSARY_OVERVIEW_TEXT = "（登録された用語はありません）"


def _glossary_overview_tier(
    card: VocabCard, stats: VocabCardStats, weak_accuracy_percent: float
) -> int:
    """優先順（チェック付き→連続誤答数の多い順→正答率の低い順→未解答→その他）の
    5段のどこに属するかを返す（0が最優先、C-D2）。

    各段は排他的なバケットとする（1つの単純な数値キーで「正答率の低い順」と「その他」を
    同時に表現しようとすると、正答率の高い「その他」が常に未解答より先に来てしまい
    `未解答→その他`の順序を表現できないため、段ごとに分けるのが最も素直な実装）。
    「正答率の低い順」は既存の「苦手」判定（`is_weak_card`・`vocab.weak_accuracy_percent`、
    単語帳一覧の絞り込みと同じ基準）に合わせ、連続誤答が無い解答済みカードのうち
    苦手なものに限定する（CLAUDE.md DRYの原則）。
    """
    if card.is_checked:
        return 0
    if stats.consecutive_incorrect >= 1:
        return 1
    if is_weak_card(stats, weak_accuracy_percent):
        return 2
    if stats.correct_count + stats.incorrect_count == 0:
        return 3
    return 4  # その他（解答済みで苦手でも連続誤答もない）


def _glossary_overview_sort_key(
    card: VocabCard, stats_by_card: dict[int, VocabCardStats], weak_accuracy_percent: float
) -> tuple[int, float, int, int]:
    """段の中の順序：段1（連続誤答）は多い順、段2（苦手）は正答率の低い順。
    他の段は登録順（`display_order`→`id`）で安定させる（過剰な一般化を避ける、C-D2）。
    """
    stats = stats_by_card[card.id]
    tier = _glossary_overview_tier(card, stats, weak_accuracy_percent)
    secondary = 0.0
    if tier == 1:
        secondary = -stats.consecutive_incorrect
    elif tier == 2:
        secondary = stats.accuracy_percent or 0.0
    return (tier, secondary, card.display_order, card.id)


def _format_overview_line(
    card: VocabCard, stats: VocabCardStats, weak_accuracy_percent: float
) -> str:
    """「・用語（別名1、別名2）: 意味［正答率 60%（3/5）・連続誤答 2回・要復習］」の形式
    （未解答のカードは成績注記自体を省略する）。「・用語（別名）: 意味」部分は
    `_format_glossary_label`（区切りの全角化・改行潰しを含む、B-D11・C-D5）を共有し、
    成績注記のみを追加する。
    """
    label = _format_glossary_label(card)

    total_answers = stats.correct_count + stats.incorrect_count
    if total_answers == 0:
        return label

    notes = [f"正答率 {stats.accuracy_percent:.0f}%（{stats.correct_count}/{total_answers}）"]
    if stats.consecutive_incorrect >= 1:
        notes.append(f"連続誤答 {stats.consecutive_incorrect}回")
    if is_weak_card(stats, weak_accuracy_percent):
        notes.append("要復習")
    return f"{label}［{'・'.join(notes)}］"


def build_glossary_overview(session: Session, goal: Goal, *, max_chars: int) -> str:
    """日次フィードバック・目標相談への参考用語（`{{glossary}}`）を組み立てる
    （開発Todo_単語帳_v1.0 要件C）。

    `build_glossary_reference`（要件B、報告・テーマ本文に実際に用語が出てくるカードだけに
    絞る「マッチ型」）とは選定方法が異なり、その目標の`use_in_ai=True`の単語帳のカードを
    全て対象に、成績に基づく優先順（`_glossary_overview_sort_key`、C-D2）で並べる。
    資格試験以外の目標・対象カードが無い場合は`NO_GLOSSARY_OVERVIEW_TEXT`を返す。
    禁止語を含むカードは除外する（既存B実装と同じ方針）。`max_chars`を超えない範囲で、
    行の単位で打ち切る（最低1行は含める、`build_glossary_reference`と同じ打ち切り方式）。
    """
    cards = eligible_glossary_cards(session, goal)
    if not cards:
        return NO_GLOSSARY_OVERVIEW_TEXT
    forbidden_keys = question_safety.list_enabled_forbidden_term_keys(session)
    cards = [
        card
        for card in cards
        if not question_safety.contains_any_forbidden_term(
            forbidden_term_search_text(card), forbidden_keys
        )
    ]
    if not cards:
        return NO_GLOSSARY_OVERVIEW_TEXT

    stats_by_card = compute_card_stats(session, [card.id for card in cards])
    weak_accuracy_percent = setting_reader.get_int(session, VOCAB_WEAK_ACCURACY_PERCENT)
    ordered = sorted(
        cards,
        key=lambda card: _glossary_overview_sort_key(card, stats_by_card, weak_accuracy_percent),
    )

    lines: list[str] = []
    total_chars = 0
    for card in ordered:
        line = _format_overview_line(card, stats_by_card[card.id], weak_accuracy_percent)
        if lines and total_chars + len(line) > max_chars:
            break
        lines.append(line)
        total_chars += len(line)
    return "\n".join(lines) if lines else NO_GLOSSARY_OVERVIEW_TEXT
