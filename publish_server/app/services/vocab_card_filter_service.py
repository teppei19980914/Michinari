"""単語帳カードの絞り込み・成績集計（開発Todo_Web版問題集・ガント充実_v1.0 D-4）。

`backend/app/services/vocab_service.py`の`filter_cards`・`_stats_from_answer_logs`・
`_mastered_from_answer_logs`と同一ロジックの複製。publish_serverはbackendとは別プロセス・
別デプロイ単位のため、既存モジュールを直接importできない（D-24と同じ理由）。

**backend側のロジックを変更した場合は、このモジュールも追従すること**（二重実装の
追従漏れ防止、3章のテスト方針で両者が同じ判定結果になることを保証する）。

ここで扱う「カード」はORMオブジェクトではなく、`published_vocab_deck.cards_json`を
デコードした辞書（`VocabCardIn`のフィールドを持つ）である。キーは常に`local_card_id`を使う
（ローカル側`VocabCard.id`相当）。
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.published_vocab_answer_record import PublishedVocabAnswerRecord
from app.services.exceptions import ValidationError

_CARD_TYPE_FILTERS = {"ALL", "TERM", "SITUATION"}
_FILTER_KEYS = {
    "ALL",
    "CHECKED",
    "EVER_WRONG",
    "CONSECUTIVE_WRONG",
    "WEAK",
    "UNANSWERED",
    "UNMASTERED",
}


@dataclass(frozen=True)
class CardStats:
    correct_count: int
    incorrect_count: int
    accuracy_percent: float | None
    consecutive_incorrect: int


_EMPTY_STATS = CardStats(
    correct_count=0, incorrect_count=0, accuracy_percent=None, consecutive_incorrect=0
)


def fetch_answer_logs_by_card(
    db: Session, account_id: int, local_card_ids: list[int]
) -> dict[int, list[tuple[bool, datetime]]]:
    """指定カードの全回答履歴を1回のクエリでカードIDごとにまとめて取得する（N+1禁止）。

    集計キーは`account_id + local_card_id`（D-43）。`vocab_deck_snapshot_id`（チャンク行ID）
    ではなくこちらを使う理由：単語帳はD-42で複数チャンク行へ分割保存されるため、再公開の
    たびにカードが属するチャンク行が変わりうる。チャンク行ID基準で集計すると、カードが
    別のチャンクへ移動した途端に過去の回答実績が切り離されてしまう。`local_card_id`は
    ローカル側`VocabCard.id`（同一アカウント内の同一ローカルDBでは一意）のため、
    `account_id`と組み合わせれば再公開後も安定した集計キーになる。

    `account_id`で絞り込むのは、他アカウントの回答ログ（`local_card_id`はアカウントを
    またいで数値が衝突しうる＝別のローカルインストールの別デッキで同じ値になりうる）が
    混入しないようにするため（D-42脅威分析「I 情報漏洩」対策）。
    """
    if not local_card_ids:
        return {}
    rows = (
        db.query(
            PublishedVocabAnswerRecord.local_card_id,
            PublishedVocabAnswerRecord.is_correct,
            PublishedVocabAnswerRecord.answered_at,
        )
        .filter(
            PublishedVocabAnswerRecord.account_id == account_id,
            PublishedVocabAnswerRecord.local_card_id.in_(local_card_ids),
        )
        .order_by(
            PublishedVocabAnswerRecord.local_card_id,
            PublishedVocabAnswerRecord.answered_at,
            PublishedVocabAnswerRecord.id,
        )
        .all()
    )
    grouped: dict[int, list[tuple[bool, datetime]]] = defaultdict(list)
    for local_card_id, is_correct, answered_at in rows:
        grouped[local_card_id].append((is_correct, answered_at))
    return grouped


def stats_from_logs(
    card_ids: list[int], grouped: dict[int, list[tuple[bool, datetime]]]
) -> dict[int, CardStats]:
    stats: dict[int, CardStats] = {}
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
        stats[card_id] = CardStats(
            correct_count=correct,
            incorrect_count=incorrect,
            accuracy_percent=correct / len(logs) * 100,
            consecutive_incorrect=streak,
        )
    return stats


def compute_mastered_card_ids(
    grouped: dict[int, list[tuple[bool, datetime]]], mastery_streak: int
) -> set[int]:
    if mastery_streak <= 0:
        return set()
    return {
        card_id
        for card_id, logs in grouped.items()
        if len(logs) >= mastery_streak
        and all(is_correct for is_correct, _ in logs[-mastery_streak:])
    }


def filter_cards_by_type(cards: list[dict], card_type_filter: str) -> list[dict]:
    if card_type_filter not in _CARD_TYPE_FILTERS:
        raise ValidationError(f"Unknown card_type: {card_type_filter}")
    if card_type_filter == "ALL":
        return cards
    return [card for card in cards if card["card_type"] == card_type_filter]


def filter_cards(
    cards: list[dict],
    stats_by_card: dict[int, CardStats],
    *,
    filter_key: str,
    weak_accuracy_percent: float,
    mastered_card_ids: frozenset[int],
) -> list[dict]:
    if filter_key not in _FILTER_KEYS:
        raise ValidationError(f"Unknown filter: {filter_key}")
    if filter_key == "ALL":
        return cards
    if filter_key == "CHECKED":
        return [card for card in cards if card["is_checked"]]
    if filter_key == "EVER_WRONG":
        return [card for card in cards if stats_by_card[card["local_card_id"]].incorrect_count > 0]
    if filter_key == "CONSECUTIVE_WRONG":
        return [
            card
            for card in cards
            if stats_by_card[card["local_card_id"]].consecutive_incorrect >= 1
        ]
    if filter_key == "WEAK":
        return [
            card
            for card in cards
            if (accuracy := stats_by_card[card["local_card_id"]].accuracy_percent) is not None
            and accuracy < weak_accuracy_percent
        ]
    if filter_key == "UNMASTERED":
        return [card for card in cards if card["local_card_id"] not in mastered_card_ids]
    # filter_key == "UNANSWERED"
    return [
        card
        for card in cards
        if stats_by_card[card["local_card_id"]].correct_count
        + stats_by_card[card["local_card_id"]].incorrect_count
        == 0
    ]
