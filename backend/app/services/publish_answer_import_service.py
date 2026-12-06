"""Webでの回答履歴のローカルへの取込（開発Todo_Web公開_v1.0 単位5）。

publish_serverの`quiz_answer_record`はWeb/ローカルどちらが起源かを区別しない設計
（`publish_answer_sync_service.py`参照）のため、ローカルにまだ無い
`client_answer_uuid`だけを新規のWeb回答として取り込む（二重取込防止。ローカル自身が
アップロードした行は、アップロード時に同じuuidで`QuizAnswerLog`へ保存済みのため
自然に除外される）。

単語帳由来（`vocab_card_id`が入っている）問題の解答履歴（`QuizAnswerLog`）のみを対象に
する（D-03・D-29と同じ対象）。「単語帳の問題集」という別のクイズモード（`VocabAnswerLog`）
はWebに一切公開していないため、本機能の対象外（取込先データは存在しない）。

取り込んだ時点で該当するローカルの`quiz_question`行が既に削除されている
（カード編集による作り直し等、`quiz_service.delete_questions_for_vocab_card`参照）場合は、
その1件だけスキップし残りの取込は続ける（本単位着手時に利用者確認事項として記録が
無かったため、他の一括処理〈`publish_service.record_local_answers`等〉と同じ
「個別スキップ・全体は失敗させない」慣用句で本セッション中に決定した）。

間隔の再計算ロジック自体は持たず、`quiz_service.apply_remote_answers`（`record_answer`と
同じ`_advance_interval`を共有）を呼ぶだけに留める（CLAUDE.md DRYの原則）。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.services import publish_client_service, quiz_service
from app.services.quiz_service import RemoteAnswerEvent


@dataclass(frozen=True)
class ImportResult:
    imported_count: int
    skipped_count: int


def _existing_client_answer_uuids(session: Session) -> set[str]:
    return {
        row[0]
        for row in session.execute(
            select(QuizAnswerLog.client_answer_uuid).where(
                QuizAnswerLog.client_answer_uuid.is_not(None)
            )
        ).all()
    }


def _vocab_sourced_questions_by_id(session: Session) -> dict[int, QuizQuestion]:
    return {
        question.id: question
        for question in session.execute(
            select(QuizQuestion).where(QuizQuestion.vocab_card_id.is_not(None))
        ).scalars()
    }


def import_remote_answers(
    session: Session, server_url: str, api_token: str, timeout_seconds: int
) -> ImportResult:
    """未取込のWeb回答を取得し、対応するローカルの問題へ反映する。

    取得（1回のHTTP GET）が失敗した場合は例外がそのまま伝播し、ローカルへは何も
    反映されない（取得後にまとめて反映するため、通信が途中で失敗しても部分的には
    反映されない）。
    """
    records = publish_client_service.fetch_quiz_answers(server_url, api_token, timeout_seconds)
    if not records:
        return ImportResult(imported_count=0, skipped_count=0)

    existing_uuids = _existing_client_answer_uuids(session)
    questions_by_id = _vocab_sourced_questions_by_id(session)

    new_by_question_id: dict[int, list[RemoteAnswerEvent]] = defaultdict(list)
    skipped_count = 0
    for record in records:
        uuid = record["client_answer_uuid"]
        if uuid in existing_uuids:
            skipped_count += 1
            continue
        question = questions_by_id.get(record["local_question_id"])
        if question is None:
            skipped_count += 1
            continue
        new_by_question_id[question.id].append(
            RemoteAnswerEvent(
                is_correct=record["is_correct"],
                answered_at=datetime.fromisoformat(record["answered_at"]),
                client_answer_uuid=uuid,
            )
        )

    imported_count = 0
    for question_id, events in new_by_question_id.items():
        imported_count += quiz_service.apply_remote_answers(
            session, questions_by_id[question_id], events
        )
    session.flush()
    return ImportResult(imported_count=imported_count, skipped_count=skipped_count)
