"""復習クイズの出題選択・解答記録・テーマ変更時の削除（開発Todo_復習クイズ_v1.0、
開発Todo_単語帳_v1.0 要件Bで単語帳由来の出所を追加）。

AI呼び出しは含まない（`quiz_generation_service`・`vocab_quiz_generation_service`が担う）。
間隔の算出（正解で次の間隔へ、不正解で最初の間隔へ）・出題対象の選定
（`next_due_date <= 今日`、資格試験・読書の進行中の目標のみ）はいずれもDB読み取りと
単純な配列参照のみで行う。
"""

import datetime as dt
import hashlib
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.constants.app_setting_keys import QUIZ_DAILY_LIMIT, QUIZ_INTERVAL_DAYS
from app.constants.enums import GoalCategory, GoalStatus
from app.models.base import ensure_utc, utcnow
from app.models.goal import Goal
from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.models.recap import RecapTheme
from app.models.vocab import VocabCard, VocabDeck
from app.services import setting_reader, vocab_service
from app.services.exceptions import NotFoundError

#: テーマ由来の出題対象の目標種別（今日の復習は資格試験限定、仕様変更2026-12-03。
#: 読書は対象外とした。単語帳由来は`vocab_service.ai_eligible_deck_conditions`で
#: 別途EXAM限定済み）。
_ELIGIBLE_CATEGORIES = (GoalCategory.EXAM,)


def get_question(session: Session, question_id: int) -> QuizQuestion:
    question = session.get(QuizQuestion, question_id)
    if question is None:
        raise NotFoundError("quiz_question", question_id)
    return question


def list_vocab_sourced_questions_for_deck(session: Session, deck_id: int) -> list[QuizQuestion]:
    """単語帳デッキ由来（`vocab_card_id`がそのデッキのカードに実在する）の問題一覧
    （Web公開機能・単位4：`publish_snapshot_builder.build_quiz_snapshot`・
    `publish_answer_sync_service._pending_answer_logs`の共通処理、D-03）。
    """
    card_ids = [
        row[0]
        for row in session.execute(select(VocabCard.id).where(VocabCard.deck_id == deck_id)).all()
    ]
    if not card_ids:
        return []
    return list(
        session.execute(
            select(QuizQuestion)
            .where(QuizQuestion.vocab_card_id.in_(card_ids))
            .order_by(QuizQuestion.id)
        )
        .scalars()
        .all()
    )


def _due_theme_questions(session: Session, today: dt.date, goal_id: int) -> list[QuizQuestion]:
    """テーマ由来の出題対象（指定した資格試験目標がACTIVEな場合のみ）。"""
    return list(
        session.scalars(
            select(QuizQuestion)
            .join(RecapTheme, RecapTheme.id == QuizQuestion.theme_id)
            .join(Goal, Goal.id == RecapTheme.goal_id)
            .where(
                QuizQuestion.next_due_date <= today,
                Goal.id == goal_id,
                Goal.status == GoalStatus.ACTIVE,
                Goal.category.in_(_ELIGIBLE_CATEGORIES),
            )
        ).all()
    )


def _due_vocab_questions(session: Session, today: dt.date, goal_id: int) -> list[QuizQuestion]:
    """単語帳由来の出題対象（指定した資格試験目標の`use_in_ai=True`の単語帳のみ、B-D13）。"""
    return list(
        session.scalars(
            select(QuizQuestion)
            .join(VocabCard, VocabCard.id == QuizQuestion.vocab_card_id)
            .join(VocabDeck, VocabDeck.id == VocabCard.deck_id)
            .join(Goal, Goal.id == VocabDeck.goal_id)
            .where(
                QuizQuestion.next_due_date <= today,
                Goal.id == goal_id,
                *vocab_service.ai_eligible_deck_conditions(),
            )
        ).all()
    )


def _daily_order_key(today: dt.date, question_id: int) -> str:
    """日付と問題IDから作るハッシュ値（B-U2）。同じ日のうちは開き直しても並びが変わらず、
    翌日には変わる。出所（テーマ／単語帳）を区別せず完全ランダムに混ぜるために使う。
    """
    return hashlib.sha256(f"{today.isoformat()}:{question_id}".encode()).hexdigest()


def get_due_questions(session: Session, today: dt.date, goal_id: int) -> list[QuizQuestion]:
    """指定した目標について今日出題すべきクイズ（テーマ由来・単語帳由来の両方）を、
    1日の上限（`quiz.daily_limit`）まで返す。

    今日の復習は資格試験目標に限る（仕様変更2026-12-03。ダッシュボードで選択中の目標の
    問題だけを出題する）。紐づく目標が進行中（ACTIVE）であること、単語帳由来は
    `use_in_ai=True`の単語帳のもののみを対象とする（B-U1・B-U4）。
    出所を区別せず、日付とIDから作るハッシュ値の順に並べる（B-U2。同じ日のうちは開き直しても
    並びが変わらず、翌日には変わる）。
    """
    limit = setting_reader.get_int(session, QUIZ_DAILY_LIMIT)
    due = _due_theme_questions(session, today, goal_id) + _due_vocab_questions(
        session, today, goal_id
    )
    due.sort(key=lambda question: _daily_order_key(today, question.id))
    return due[:limit]


def count_questions_for_theme(session: Session, theme_id: int) -> int:
    """テーマが持つクイズの件数（0＝未生成。テーマ詳細の「作る」／「作り直す」表示分け用）。"""
    return count_questions_by_theme(session, [theme_id]).get(theme_id, 0)


def count_questions_by_theme(session: Session, theme_ids: list[int]) -> dict[int, int]:
    """複数テーマのクイズ件数を1回の問い合わせで返す（テーマ一覧表示用、N+1禁止）。"""
    if not theme_ids:
        return {}
    rows = session.execute(
        select(QuizQuestion.theme_id, func.count(QuizQuestion.id))
        .where(QuizQuestion.theme_id.in_(theme_ids))
        .group_by(QuizQuestion.theme_id)
    ).all()
    return dict(rows)


def _advance_interval(question: QuizQuestion, is_correct: bool, intervals: list[int]) -> None:
    """間隔を進める（正解）か最初の間隔へ戻す（不正解）。`record_answer`・
    `apply_remote_answers`（Web公開機能・単位5）の共通処理（CLAUDE.md DRYの原則）。
    """
    if is_correct and intervals:
        question.interval_index = min(question.interval_index + 1, len(intervals) - 1)
    else:
        question.interval_index = 0


def record_answer(session: Session, question: QuizQuestion, is_correct: bool) -> QuizQuestion:
    """解答を記録し、間隔を進める（正解）か最初の間隔へ戻す（不正解）。

    `quiz_answer_log`へ1行追加する（分析用、テーマが変更されても削除しない）。出所
    （テーマ／単語帳）に関わらず今日の復習側の解答履歴にのみ記録する（単語帳の成績
    `vocab_answer_log`には記録しない、B-U3）。
    """
    intervals = setting_reader.get_int_list(session, QUIZ_INTERVAL_DAYS)
    now = utcnow()
    _advance_interval(question, is_correct, intervals)
    days = intervals[question.interval_index] if intervals else 1
    question.next_due_date = now.date() + dt.timedelta(days=days)
    question.last_answered_at = now
    session.add(
        QuizAnswerLog(
            theme_id=question.theme_id,
            vocab_card_id=question.vocab_card_id,
            question_id=question.id,
            is_correct=is_correct,
            answered_at=now,
        )
    )
    session.flush()
    return question


@dataclass(frozen=True)
class RemoteAnswerEvent:
    """Web上で回答された1件分（Web公開機能・単位5、`publish_answer_import_service.py`が
    publish_serverから取得した`quiz_answer_record`を変換して渡す）。
    """

    is_correct: bool
    answered_at: dt.datetime
    client_answer_uuid: str


def apply_remote_answers(
    session: Session, question: QuizQuestion, remote_answers: list[RemoteAnswerEvent]
) -> int:
    """Web回答履歴のローカル取込（開発Todo_Web公開_v1.0 単位5）。

    同じ問題にPCとWebの両方で回答した場合、間隔の算出は`answered_at`の時系列順に行う
    （PCで先に回答済みの区間にWebの回答が割り込む「順序の逆転」が起きうるため）。
    新しい回答がすべて既存の解答履歴より後なら`_advance_interval`を順に適用するだけで
    足りるが、割り込みが起きている場合は既存分も含め全履歴を時系列順に再生して
    `interval_index`を再計算する（間隔の算出ロジック自体は`record_answer`と同じ
    `_advance_interval`を再利用し、二重実装はしない）。

    返り値は新規に取り込んだ件数。
    """
    if not remote_answers:
        return 0
    existing_logs = list(
        session.scalars(
            select(QuizAnswerLog)
            .where(QuizAnswerLog.question_id == question.id)
            .order_by(QuizAnswerLog.answered_at)
        ).all()
    )
    intervals = setting_reader.get_int_list(session, QUIZ_INTERVAL_DAYS)
    sorted_new = sorted(remote_answers, key=lambda event: ensure_utc(event.answered_at))
    needs_replay = bool(existing_logs) and ensure_utc(sorted_new[0].answered_at) < ensure_utc(
        existing_logs[-1].answered_at
    )
    if needs_replay:
        merged = sorted(
            [(ensure_utc(log.answered_at), log.is_correct) for log in existing_logs]
            + [(ensure_utc(event.answered_at), event.is_correct) for event in sorted_new],
            key=lambda item: item[0],
        )
        question.interval_index = 0
        for _, is_correct in merged:
            _advance_interval(question, is_correct, intervals)
        last_answered_at = merged[-1][0]
    else:
        for event in sorted_new:
            _advance_interval(question, event.is_correct, intervals)
        last_answered_at = ensure_utc(sorted_new[-1].answered_at)
    days = intervals[question.interval_index] if intervals else 1
    question.next_due_date = last_answered_at.date() + dt.timedelta(days=days)
    question.last_answered_at = last_answered_at
    for event in sorted_new:
        session.add(
            QuizAnswerLog(
                theme_id=question.theme_id,
                vocab_card_id=question.vocab_card_id,
                question_id=question.id,
                is_correct=event.is_correct,
                answered_at=event.answered_at,
                client_answer_uuid=event.client_answer_uuid,
                uploaded_at=utcnow(),
            )
        )
    session.flush()
    return len(sorted_new)


def delete_questions_for_vocab_card(session: Session, vocab_card_id: int) -> None:
    """カードを出典とする`quiz_question`をすべて削除する（開発Todo_単語帳_v1.0 要件B）。

    カードの用語・意味・別名を編集したとき、古い内容のまま出題し続けないよう呼び出し元
    （`app/api/vocab.py`の`update_vocab_card`）から呼ぶ（`delete_questions_for_theme`と
    同じ「呼び出し元から明示的に呼ぶ」方式）。次回の起動時バッチかボタンで作り直される。
    カード自体の削除はCASCADEで連動するため、ここでは呼ばない。
    """
    stmt = select(QuizQuestion).where(QuizQuestion.vocab_card_id == vocab_card_id)
    for question in session.scalars(stmt).all():
        session.delete(question)
    session.flush()


def delete_questions_for_theme(session: Session, theme_id: int, *, only_unanswered: bool) -> None:
    """テーマに紐づく`quiz_question`を削除する（`quiz_answer_log`は削除しない）。

    `only_unanswered=True`（利用者操作「作り直す」）は未出題（`last_answered_at`が
    NULL）の行のみを削除し、解答済み（進行中）の行は残す。`only_unanswered=False`
    （テーマの改名・統合・再構築、目標のアーカイブ・削除）は全行を削除する
    （開発Todo §0 U3）。
    """
    stmt = select(QuizQuestion).where(QuizQuestion.theme_id == theme_id)
    if only_unanswered:
        stmt = stmt.where(QuizQuestion.last_answered_at.is_(None))
    for question in session.scalars(stmt).all():
        session.delete(question)
    session.flush()
