"""単語帳カードへの回答API向けサービス（開発Todo_Web版問題集・ガント充実_v1.0 単位B、
D-2・D-3・D-7・D-21。単語帳の分割保存統合表示はD-42・D-43）。

旧`answer_question`（`published_quiz_question.correct_choice_index`との照合）を作り直した
もの。本機能はカードをその場で出題するInstantQuiz方式のため、正誤はビューア側で既に
判定済みの値（`is_correct`）をそのまま受け取って記録する（`app/schemas/vocab_quiz.py`の
docstring参照、サーバ側で再判定すべき秘匿の正解が無いため）。

同一`client_answer_uuid`での再送は、新しい回答として記録せず既存の集計をそのまま返す
（冪等性、旧実装と同じ方針）。
"""

import json

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.account import PublishAccount
from app.models.base import utcnow
from app.models.published_vocab_answer_record import PublishedVocabAnswerRecord
from app.models.snapshot_vocab import PublishedVocabDeck
from app.services import view_service
from app.services.exceptions import DuplicateClientAnswerUuidError, VocabCardNotFoundError


def _card_answer_stats(db: Session, account_id: int, local_card_id: int) -> tuple[int, int]:
    """D-43：集計キーは`account_id + local_card_id`（`vocab_card_filter_service`と同じ方針）。"""
    rows = (
        db.query(PublishedVocabAnswerRecord.is_correct)
        .filter(
            PublishedVocabAnswerRecord.account_id == account_id,
            PublishedVocabAnswerRecord.local_card_id == local_card_id,
        )
        .all()
    )
    answered_count = len(rows)
    correct_count = sum(1 for (is_correct,) in rows if is_correct)
    return answered_count, correct_count


def _find_chunk_for_card(
    group: view_service.VocabDeckGroup, local_card_id: int
) -> PublishedVocabDeck | None:
    """`local_card_id`が属するチャンク行（D-42）を、論理デッキの全チャンクから探す。"""
    for chunk in group.chunks:
        card_ids = {card["local_card_id"] for card in json.loads(chunk.cards_json)}
        if local_card_id in card_ids:
            return chunk
    return None


def record_vocab_card_answer(
    db: Session,
    account: PublishAccount,
    local_deck_id: int,
    local_card_id: int,
    chosen_index: int,
    is_correct: bool,
    client_answer_uuid: str,
) -> tuple[int, int]:
    """回答を記録する。戻り値は`(answered_count, correct_count)`（そのカードの累計）。

    検索は`account_id`も条件に含める（D-21。他アカウントの`client_answer_uuid`を知って
    いれば再送で集計を取得できるというIDOR的な経路を防ぐ、`answer_question`の旧実装と
    同じ理由）。`local_card_id`がどのチャンク行（`vocab_deck_snapshot_id`）に属するかは
    `account_id`で絞り込んだ論理デッキ（`get_vocab_deck_group`）の中からのみ解決する
    （D-42脅威分析「E 権限昇格」対策：他アカウントのカードに回答を記録できない）。
    """
    group = view_service.get_vocab_deck_group(
        db, account, local_deck_id
    )  # 存在・所有確認（IDOR対策）

    existing = (
        db.query(PublishedVocabAnswerRecord)
        .filter(
            PublishedVocabAnswerRecord.client_answer_uuid == client_answer_uuid,
            PublishedVocabAnswerRecord.account_id == account.id,
        )
        .first()
    )
    if existing is not None:
        return _card_answer_stats(db, account.id, existing.local_card_id)

    chunk = _find_chunk_for_card(group, local_card_id)
    if chunk is None:
        raise VocabCardNotFoundError(local_card_id)

    db.add(
        PublishedVocabAnswerRecord(
            account_id=account.id,
            vocab_deck_snapshot_id=chunk.id,
            local_card_id=local_card_id,
            chosen_index=chosen_index,
            is_correct=is_correct,
            answered_at=utcnow(),
            client_answer_uuid=client_answer_uuid,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        # `client_answer_uuid`はDB全体でUNIQUE（上記の検索はこのアカウントの行のみを見るため、
        # 他アカウントが先に同じ値を使っていた場合はここで一意制約違反になる）。
        db.rollback()
        raise DuplicateClientAnswerUuidError() from None
    return _card_answer_stats(db, account.id, local_card_id)
