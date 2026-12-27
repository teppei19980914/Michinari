"""Web版問題集での回答履歴のローカルへの取込（開発Todo_Web版問題集・ガント充実_v1.0 単位C）。

旧・復習クイズ機能向けの同期基盤（`published_quiz_question`・`quiz_answer_record`、
開発Todo_Web公開_v1.0 単位4〜5）を作り直したもの。対象はワードノートタブの単語帳カード
そのもの（`vocab_card`）であり、`quiz_question`/`quiz_answer_log`（goal.category=EXAM限定の
「復習クイズ」機能、間隔反復）とは無関係（D-7）。

publish_serverの`published_vocab_answer_record`はアカウント単位で全件返る
（`publish_server/app/services/publish_service.py`
`list_account_vocab_answer_records`のdocstring参照）ため、ローカルにまだ無い
`client_answer_uuid`だけを新規のWeb回答として取り込む（二重取込防止）。

取り込んだ時点で該当するローカルの`vocab_card`行が既に削除されている場合は、その1件だけ
スキップし残りの取込は続ける（`publish_answer_import_service`の旧実装と同じ「個別スキップ・
全体は失敗させない」慣用句）。

`local_card_id`が公開時点と異なるデッキのカードを指していないかも、`local_deck_id`
（publish_server側が`published_vocab_deck.local_deck_id`をJOINして返す）と`vocab_card.
deck_id`の一致で検証してからスキップする（auth-reviewer指摘、2026-12-27）。`vocab_card.id`
はSQLiteの自動採番のみで`sqlite_autoincrement`を使っておらず、カード削除後にIDが再利用
されうるため、`local_card_id`だけでは別デッキ（＝別目標）のカードへ誤って成績が
取り込まれる経路があった。

Web→ローカルの片方向のみ（D-7）。ローカル→Web方向のアップロードは実装しない。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.vocab import VocabCard
from app.services import publish_client_service, vocab_service


@dataclass(frozen=True)
class ImportResult:
    imported_count: int
    skipped_count: int


def import_remote_answers(
    session: Session, server_url: str, api_token: str, timeout_seconds: int
) -> ImportResult:
    """未取込のWeb回答を取得し、対応するローカルのカードへ反映する。

    取得（1回のHTTP GET）が失敗した場合は例外がそのまま伝播し、ローカルへは何も
    反映されない（取得後にまとめて反映するため、通信が途中で失敗しても部分的には
    反映されない）。
    """
    records = publish_client_service.fetch_vocab_answers(server_url, api_token, timeout_seconds)
    if not records:
        return ImportResult(imported_count=0, skipped_count=0)

    existing_uuids = vocab_service.existing_vocab_answer_uuids(session)
    card_ids = {record["local_card_id"] for record in records}
    cards_by_id = {
        card.id: card
        for card in session.scalars(select(VocabCard).where(VocabCard.id.in_(card_ids))).all()
    }

    imported_count = 0
    skipped_count = 0
    for record in records:
        uuid = record["client_answer_uuid"]
        card = cards_by_id.get(record["local_card_id"])
        if uuid in existing_uuids or card is None or card.deck_id != record["local_deck_id"]:
            skipped_count += 1
            continue
        vocab_service.record_imported_answer(
            session,
            card,
            is_correct=record["is_correct"],
            answered_at=datetime.fromisoformat(record["answered_at"]),
            client_answer_uuid=uuid,
        )
        imported_count += 1
    return ImportResult(imported_count=imported_count, skipped_count=skipped_count)
