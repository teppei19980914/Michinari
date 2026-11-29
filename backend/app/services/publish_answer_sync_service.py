"""ローカル解答実績のWeb同期（開発Todo_Web公開_v1.0、単位4のセッション中に追加確定した要件）。

単語帳由来（`vocab_card_id`が入っている）問題の解答ログ（`QuizAnswerLog`）のみを対象にする
（D-03と同じ対象。`VocabAnswerLog`は別のローカル専用クイズモードのためWebには一切公開しない）。

publish_serverの`quiz_answer_record`はWeb/ローカルどちらが起源かを区別しない設計
（`client_answer_uuid`で冪等性、`local_question_id`で照合、
`publish_server/app/models/quiz_answer_record.py`のdocstring参照）。既存テーブル・既存の
正誤判定方式にそのまま乗せる。

ローカルの`QuizAnswerLog`は「どの選択肢を選んだか」(`chosen_index`)を保存していない
（既存の復習クイズ機能の挙動は変更しない）。publish_server側は`chosen_index`がNOT NULLの
ため、アップロード時に正解時は`correct_choice_index`、不正解時は「正解以外の最初のindex」を
代入して再構成する（Web側は正誤件数の集計表示にしか使わず、誤答の内容自体は表示しないため
実害がない簡略化）。
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.base import utcnow
from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.models.vocab import VocabCard
from app.services import publish_client_service


def _pending_answer_logs(session: Session, deck_id: int) -> list[QuizAnswerLog]:
    """そのデッキの単語帳由来の問題に対する、未アップロードの解答ログを返す。"""
    card_ids = [
        row[0]
        for row in session.execute(select(VocabCard.id).where(VocabCard.deck_id == deck_id)).all()
    ]
    if not card_ids:
        return []
    question_ids = [
        row[0]
        for row in session.execute(
            select(QuizQuestion.id).where(QuizQuestion.vocab_card_id.in_(card_ids))
        ).all()
    ]
    if not question_ids:
        return []
    return list(
        session.execute(
            select(QuizAnswerLog).where(
                QuizAnswerLog.question_id.in_(question_ids),
                QuizAnswerLog.uploaded_at.is_(None),
            )
        ).scalars()
    )


def _reconstruct_chosen_index(is_correct: bool, correct_choice_index: int) -> int:
    if is_correct:
        return correct_choice_index
    return (correct_choice_index + 1) % 4


def sync_pending_answers(session: Session, server_url: str, api_token: str, deck_id: int) -> int:
    """未アップロードの解答ログをpublish_serverへ送り、成功分の`uploaded_at`を更新する。

    返り値はアップロードした件数。対象が無い場合は何もせず0を返す（接続未確認でも
    呼び出し元で先に`PublishNotConnectedError`が出ているため、ここでは常に接続済み前提）。
    """
    logs = _pending_answer_logs(session, deck_id)
    if not logs:
        return 0

    question_by_id = {
        question.id: question
        for question in session.execute(
            select(QuizQuestion).where(QuizQuestion.id.in_([log.question_id for log in logs]))
        ).scalars()
    }

    # 送信前にuuidを確定・保存する（再試行時も同じ値を使うことが冪等性の前提）。
    for log in logs:
        if log.client_answer_uuid is None:
            log.client_answer_uuid = str(uuid.uuid4())
    session.flush()

    entries = []
    for log in logs:
        question = question_by_id[log.question_id]
        entries.append(
            {
                "local_question_id": question.id,
                "chosen_index": _reconstruct_chosen_index(
                    log.is_correct, question.correct_choice_index
                ),
                "is_correct": log.is_correct,
                "answered_at": log.answered_at.isoformat(),
                "client_answer_uuid": log.client_answer_uuid,
            }
        )
    publish_client_service.upload_quiz_answers(server_url, api_token, deck_id, entries)

    now = utcnow()
    for log in logs:
        log.uploaded_at = now
    session.flush()
    return len(logs)
