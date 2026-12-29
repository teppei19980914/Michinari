"""公開APIトークンで認証されたローカルアプリからのスナップショット受信・差し替え・
公開停止（開発Todo_Web公開_v1.0 単位2、D-01・D-07・D-10・D-20。開発Todo_Web版問題集・
ガント充実_v1.0 単位Bで問題集まわりを作り直し）。

アップロードは`(account_id, local_goal_id)`／`(account_id, local_deck_id)`単位のupsert
（同一local_goal_id／同一local_deck_idで上書き、単位2テスト観点）。単語帳は`max_vocab_cards`
件（D-20）を超えるとエラーにせず、その件数ごとに複数チャンク行へ自動分割保存する
（D-42、`upsert_vocab_deck`参照）。

公開停止（`delete_*`）は、対象が存在しない場合も冪等に成功する（`session_service.
delete_session`と同じ方針）。
"""

import json

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.account import PublishAccount
from app.models.published_vocab_answer_record import PublishedVocabAnswerRecord
from app.models.snapshot_gantt import PublishedGanttSnapshot
from app.models.snapshot_vocab import PublishedVocabDeck
from app.schemas.gantt import GanttSnapshotUploadRequest
from app.schemas.vocab import VocabDeckUploadRequest
from app.services.exceptions import SnapshotTooLargeError


def _check_snapshot_size(serialized: str) -> None:
    """D-20：スナップショット1件あたりの最大サイズ（JSON化後）を検証する。"""
    settings = get_settings()
    actual_bytes = len(serialized.encode("utf-8"))
    if actual_bytes > settings.max_snapshot_bytes:
        raise SnapshotTooLargeError(actual_bytes, settings.max_snapshot_bytes)


def _find_gantt_snapshot(
    db: Session, account: PublishAccount, local_goal_id: int
) -> PublishedGanttSnapshot | None:
    return (
        db.query(PublishedGanttSnapshot)
        .filter(
            PublishedGanttSnapshot.account_id == account.id,
            PublishedGanttSnapshot.local_goal_id == local_goal_id,
        )
        .first()
    )


def _find_vocab_deck_chunks(
    db: Session, account: PublishAccount, local_deck_id: int
) -> dict[int, PublishedVocabDeck]:
    """同一論理デッキ（`local_deck_id`）の既存チャンク行を`chunk_index`でまとめて取得する（D-42）。"""
    rows = (
        db.query(PublishedVocabDeck)
        .filter(
            PublishedVocabDeck.account_id == account.id,
            PublishedVocabDeck.local_deck_id == local_deck_id,
        )
        .all()
    )
    return {deck.chunk_index: deck for deck in rows}


def upsert_gantt_snapshot(
    db: Session,
    account: PublishAccount,
    local_goal_id: int,
    body: GanttSnapshotUploadRequest,
) -> PublishedGanttSnapshot:
    items_json = json.dumps([item.model_dump(mode="json") for item in body.items])
    columns_json = json.dumps([column.model_dump(mode="json") for column in body.columns])
    cells_json = json.dumps([cell.model_dump(mode="json") for cell in body.cells])
    holidays_json = json.dumps([holiday.isoformat() for holiday in body.holidays])
    _check_snapshot_size(items_json + columns_json + cells_json + holidays_json)

    snapshot = _find_gantt_snapshot(db, account, local_goal_id)
    if snapshot is None:
        snapshot = PublishedGanttSnapshot(account_id=account.id, local_goal_id=local_goal_id)
        db.add(snapshot)
    snapshot.goal_name = body.goal_name
    snapshot.items_json = items_json
    snapshot.columns_json = columns_json
    snapshot.cells_json = cells_json
    snapshot.holidays_json = holidays_json
    db.commit()
    db.refresh(snapshot)
    return snapshot


def delete_gantt_snapshot(db: Session, account: PublishAccount, local_goal_id: int) -> None:
    db.query(PublishedGanttSnapshot).filter(
        PublishedGanttSnapshot.account_id == account.id,
        PublishedGanttSnapshot.local_goal_id == local_goal_id,
    ).delete()
    db.commit()


def upsert_vocab_deck(
    db: Session,
    account: PublishAccount,
    local_deck_id: int,
    body: VocabDeckUploadRequest,
) -> list[PublishedVocabDeck]:
    """単語帳デッキをupsertする。カード数が`max_vocab_cards`件（D-20）を超える場合は
    エラーにせず、その件数ごとに複数チャンク行（`chunk_index`昇順）へ自動分割保存する
    （D-42）。`chunk_index`はクライアントから受け取らず、受信したカード配列の順序から
    ここで機械的に採番する（D-42脅威分析「T 改ざん」対策）。

    新しいチャンク数が既存より少ない場合、余剰チャンク行を削除する（再公開でカード数が
    減った場合。D-42脅威分析「I 情報漏洩（学習データの意図しない喪失）」の対象、削除された
    チャンクに属していた回答記録はON DELETE CASCADEで連動削除される）。

    全チャンクのadd/update/deleteをまとめてから最後に1回だけ`db.commit()`する（D-44、
    途中で例外が発生した場合は何もコミットされない）。
    """
    settings = get_settings()
    chunk_size = settings.max_vocab_cards
    card_dicts = [card.model_dump(mode="json") for card in body.cards]
    chunks = [card_dicts[i : i + chunk_size] for i in range(0, len(card_dicts), chunk_size)] or [[]]

    cards_json_by_chunk = []
    for chunk in chunks:
        cards_json = json.dumps(chunk)
        _check_snapshot_size(cards_json)
        cards_json_by_chunk.append(cards_json)

    existing_chunks = _find_vocab_deck_chunks(db, account, local_deck_id)

    decks: list[PublishedVocabDeck] = []
    for chunk_index, cards_json in enumerate(cards_json_by_chunk):
        deck = existing_chunks.pop(chunk_index, None)
        if deck is None:
            deck = PublishedVocabDeck(
                account_id=account.id, local_deck_id=local_deck_id, chunk_index=chunk_index
            )
            db.add(deck)
        deck.deck_name = body.deck_name
        deck.cards_json = cards_json
        #: D-5：絞り込み閾値も公開のたびに複写する（祝日データ〈D-05〉と同じ前例）。
        deck.weak_accuracy_percent = body.weak_accuracy_percent
        deck.mastery_streak = body.mastery_streak
        decks.append(deck)

    for leftover_chunk in existing_chunks.values():
        db.delete(leftover_chunk)

    db.commit()
    for deck in decks:
        db.refresh(deck)
    return decks


def delete_vocab_deck(db: Session, account: PublishAccount, local_deck_id: int) -> None:
    """単語帳デッキの公開停止。`local_deck_id`一致の全チャンク行（D-42）をまとめて削除する。
    D-23によりORM relationshipを持たないため、紐づく回答記録
    （`published_vocab_answer_record.vocab_deck_snapshot_id`）はDB側のON DELETE CASCADEで
    連動削除する。
    """
    db.query(PublishedVocabDeck).filter(
        PublishedVocabDeck.account_id == account.id,
        PublishedVocabDeck.local_deck_id == local_deck_id,
    ).delete()
    db.commit()


def list_account_vocab_answer_records(
    db: Session, account: PublishAccount
) -> list[tuple[PublishedVocabAnswerRecord, int]]:
    """Web回答履歴のローカル取込（開発Todo_Web版問題集・ガント充実_v1.0 D-7）用の一覧取得。
    アカウント単位で返す（`vocab_deck_snapshot_id`は再公開でも変わらないため、デッキ単位の
    絞り込みは不要。ローカル側は`client_answer_uuid`で未取込分を判定する）。

    戻り値は`(回答記録, local_deck_id)`のタプル。`local_deck_id`は`published_vocab_deck`を
    JOINして取得し、ローカル側が`local_card_id`を正しいデッキのカードとしてのみ取り込める
    ようにする（auth-reviewer指摘：`local_card_id`だけだと、カードIDの再利用や複数ローカル
    インストールの運用で別デッキのカードへ誤って成績が取り込まれうる）。
    """
    rows = (
        db.query(PublishedVocabAnswerRecord, PublishedVocabDeck.local_deck_id)
        .join(
            PublishedVocabDeck,
            PublishedVocabDeck.id == PublishedVocabAnswerRecord.vocab_deck_snapshot_id,
        )
        .filter(PublishedVocabAnswerRecord.account_id == account.id)
        .order_by(PublishedVocabAnswerRecord.answered_at)
        .all()
    )
    return [(record, local_deck_id) for record, local_deck_id in rows]
