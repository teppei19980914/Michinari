"""閲覧API向けサービス（開発Todo_Web公開_v1.0 単位2、D-21。開発Todo_Web版問題集・
ガント充実_v1.0 単位Bで問題集まわりを作り直し。単語帳の分割保存統合表示はD-42）。

全クエリに`account_id`フィルタを必須化する（D-21、認可境界。他アカウントの公開物IDを
指定した場合は`SnapshotNotFoundError`になる＝IDOR対策）。絞り込み済みカード一覧
（`list_filtered_vocab_cards`）は回答前の問題一覧と同様、正解番号に相当する秘匿情報を
含めない設計を維持する（D-07の精神、`app/schemas/vocab_quiz.py`のdocstring参照）。

`_get_or_404`・`_list_by_account`は「id＋account_idで検索→無ければ404系例外」「account_idで
一覧→更新日時降順」という、D-21の要となる骨格を一箇所に集約する（同じ骨格を関数ごとに
コピペすると、将来モデルが増えた際にaccount_idガードを書き忘れるリスクが最も高いため、
dry-reviewerレビュー2026-11-28指摘）。

単語帳は`max_vocab_cards`件（D-20）超過時にサーバ側で複数チャンク行へ分割保存される
（D-42）。利用者からは分割が見えないよう、`VocabDeckGroup`で同一`local_deck_id`の全チャンクを
`chunk_index`順に束ね、1つの論理デッキとして一覧・閲覧・出題できるようにする。
"""

import json
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.account import PublishAccount
from app.models.base import Base
from app.models.snapshot_gantt import PublishedGanttSnapshot
from app.models.snapshot_vocab import PublishedVocabDeck
from app.services import vocab_card_filter_service
from app.services.exceptions import SnapshotNotFoundError


@dataclass(frozen=True)
class VocabDeckGroup:
    """同一`local_deck_id`の全チャンク行（D-42）を束ねた、利用者から見た1つの単語帳。"""

    local_deck_id: int
    deck_name: str
    card_count: int
    updated_at: datetime
    weak_accuracy_percent: int
    mastery_streak: int
    #: `chunk_index`昇順。カードがどのチャンク行に属するかの解決（回答記録の保存）に使う。
    chunks: list[PublishedVocabDeck]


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


def _group_vocab_chunks(chunks: list[PublishedVocabDeck]) -> VocabDeckGroup:
    """同一`local_deck_id`のチャンク行群を`chunk_index`昇順で束ねる（D-42）。

    `deck_name`・`weak_accuracy_percent`・`mastery_streak`はチャンク間で同一の値のはずだが
    （`publish_service.upsert_vocab_deck`が全チャンクへ同じ値を複写する）、代表値として
    `chunk_index=0`の行の値を使う。
    """
    ordered = sorted(chunks, key=lambda deck: deck.chunk_index)
    representative = ordered[0]
    return VocabDeckGroup(
        local_deck_id=representative.local_deck_id,
        deck_name=representative.deck_name,
        card_count=sum(len(json.loads(chunk.cards_json)) for chunk in ordered),
        updated_at=max(chunk.updated_at for chunk in ordered),
        weak_accuracy_percent=representative.weak_accuracy_percent,
        mastery_streak=representative.mastery_streak,
        chunks=ordered,
    )


def list_vocab_decks(db: Session, account: PublishAccount) -> list[VocabDeckGroup]:
    rows = _list_by_account(db, PublishedVocabDeck, account)
    by_local_deck_id: dict[int, list[PublishedVocabDeck]] = defaultdict(list)
    for deck in rows:
        by_local_deck_id[deck.local_deck_id].append(deck)
    groups = [_group_vocab_chunks(chunks) for chunks in by_local_deck_id.values()]
    groups.sort(key=lambda group: (group.updated_at, group.local_deck_id), reverse=True)
    return groups


def get_vocab_deck_group(
    db: Session, account: PublishAccount, local_deck_id: int
) -> VocabDeckGroup:
    """`local_deck_id`の全チャンク行を`account_id`で絞り込んで取得する（D-21・D-42、IDOR対策）。"""
    chunks = (
        db.query(PublishedVocabDeck)
        .filter(
            PublishedVocabDeck.account_id == account.id,
            PublishedVocabDeck.local_deck_id == local_deck_id,
        )
        .all()
    )
    if not chunks:
        raise SnapshotNotFoundError(local_deck_id)
    return _group_vocab_chunks(chunks)


def list_filtered_vocab_cards(
    db: Session,
    account: PublishAccount,
    local_deck_id: int,
    *,
    filter_key: str,
    card_type_filter: str,
) -> tuple[VocabDeckGroup, list[dict], dict[int, vocab_card_filter_service.CardStats]]:
    """絞り込み済みのカード一覧＋成績集計（開発Todo_Web版問題集・ガント充実_v1.0 D-4）。

    `group.weak_accuracy_percent`・`group.mastery_streak`（D-5、公開時点の値）を使って
    ワードノートと同じ判定を再現する。戻り値の`dict[int, CardStats]`は絞り込み後の
    カードのみを含む（`local_card_id`をキーとする）。

    正答率・連続不正解・マスター判定の集計は`account_id + local_card_id`ベース（D-43）で
    行う。再公開でカードが属するチャンク行（`vocab_deck_snapshot_id`）が変わっても、
    回答実績の集計が壊れないようにするため。
    """
    group = get_vocab_deck_group(db, account, local_deck_id)  # 存在・所有確認（IDOR対策）
    all_cards = [card for chunk in group.chunks for card in json.loads(chunk.cards_json)]
    cards = vocab_card_filter_service.filter_cards_by_type(all_cards, card_type_filter)
    all_card_ids = [card["local_card_id"] for card in all_cards]
    grouped = vocab_card_filter_service.fetch_answer_logs_by_card(db, account.id, all_card_ids)
    card_ids = [card["local_card_id"] for card in cards]
    stats_by_card = vocab_card_filter_service.stats_from_logs(card_ids, grouped)
    mastered = vocab_card_filter_service.compute_mastered_card_ids(grouped, group.mastery_streak)
    filtered = vocab_card_filter_service.filter_cards(
        cards,
        stats_by_card,
        filter_key=filter_key,
        weak_accuracy_percent=group.weak_accuracy_percent,
        mastered_card_ids=frozenset(mastered),
    )
    return group, filtered, stats_by_card
