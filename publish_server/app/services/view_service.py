"""閲覧API向けサービス（開発Todo_Web公開_v1.0 単位2、D-21。開発Todo_Web版問題集・
ガント充実_v1.0 単位Bで問題集まわりを作り直し）。

全クエリに`account_id`フィルタを必須化する（D-21、認可境界。他アカウントの公開物IDを
指定した場合は`SnapshotNotFoundError`になる＝IDOR対策）。絞り込み済みカード一覧
（`list_filtered_vocab_cards`）は回答前の問題一覧と同様、正解番号に相当する秘匿情報を
含めない設計を維持する（D-07の精神、`app/schemas/vocab_quiz.py`のdocstring参照）。

`_get_or_404`・`_list_by_account`は「id＋account_idで検索→無ければ404系例外」「account_idで
一覧→更新日時降順」という、D-21の要となる骨格を一箇所に集約する（同じ骨格を関数ごとに
コピペすると、将来モデルが増えた際にaccount_idガードを書き忘れるリスクが最も高いため、
dry-reviewerレビュー2026-11-28指摘）。
"""

import json
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.models.account import PublishAccount
from app.models.base import Base
from app.models.snapshot_gantt import PublishedGanttSnapshot
from app.models.snapshot_vocab import PublishedVocabDeck
from app.services import vocab_card_filter_service
from app.services.exceptions import SnapshotNotFoundError


def _get_or_404[ModelT: Base](
    db: Session,
    model: type[ModelT],
    record_id: int | None,
    account: PublishAccount,
    not_found_error: Callable[[int | None], Exception],
) -> ModelT:
    record = db.query(model).filter(model.id == record_id, model.account_id == account.id).first()
    if record is None:
        raise not_found_error(record_id)
    return record


def _list_by_account[ModelT: Base](
    db: Session, model: type[ModelT], account: PublishAccount
) -> list[ModelT]:
    return (
        db.query(model)
        .filter(model.account_id == account.id)
        .order_by(model.updated_at.desc(), model.id.desc())
        .all()
    )


def list_gantt_snapshots(db: Session, account: PublishAccount) -> list[PublishedGanttSnapshot]:
    return _list_by_account(db, PublishedGanttSnapshot, account)


def get_gantt_snapshot(
    db: Session, account: PublishAccount, snapshot_id: int
) -> PublishedGanttSnapshot:
    return _get_or_404(db, PublishedGanttSnapshot, snapshot_id, account, SnapshotNotFoundError)


def decode_holidays(holidays_json: str) -> list[str]:
    """既定値`"[]"`（単位2時点の既存行・単位4未実装の間のアップロード）を含め、常にリストを返す。"""
    return json.loads(holidays_json)


def list_vocab_decks(db: Session, account: PublishAccount) -> list[PublishedVocabDeck]:
    return _list_by_account(db, PublishedVocabDeck, account)


def get_vocab_deck(db: Session, account: PublishAccount, deck_id: int) -> PublishedVocabDeck:
    return _get_or_404(db, PublishedVocabDeck, deck_id, account, SnapshotNotFoundError)


def list_filtered_vocab_cards(
    db: Session,
    account: PublishAccount,
    deck_id: int,
    *,
    filter_key: str,
    card_type_filter: str,
) -> tuple[PublishedVocabDeck, list[dict], dict[int, vocab_card_filter_service.CardStats]]:
    """絞り込み済みのカード一覧＋成績集計（開発Todo_Web版問題集・ガント充実_v1.0 D-4）。

    `deck.weak_accuracy_percent`・`deck.mastery_streak`（D-5、公開時点の値）を使って
    ワードノートと同じ判定を再現する。戻り値の`dict[int, CardStats]`は絞り込み後の
    カードのみを含む（`local_card_id`をキーとする）。
    """
    deck = get_vocab_deck(db, account, deck_id)  # 存在・所有確認（IDOR対策）
    cards = vocab_card_filter_service.filter_cards_by_type(
        json.loads(deck.cards_json), card_type_filter
    )
    grouped = vocab_card_filter_service.fetch_answer_logs_by_card(db, deck.id)
    card_ids = [card["local_card_id"] for card in cards]
    stats_by_card = vocab_card_filter_service.stats_from_logs(card_ids, grouped)
    mastered = vocab_card_filter_service.compute_mastered_card_ids(grouped, deck.mastery_streak)
    filtered = vocab_card_filter_service.filter_cards(
        cards,
        stats_by_card,
        filter_key=filter_key,
        weak_accuracy_percent=deck.weak_accuracy_percent,
        mastered_card_ids=frozenset(mastered),
    )
    return deck, filtered, stats_by_card
