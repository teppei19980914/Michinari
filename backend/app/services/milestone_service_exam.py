"""節目のお祝い（開発Todo_節目のお祝い_v1.0）：資格試験（category=EXAM）固有の判定。

目標全体の進捗率(%)・単語帳の習得用語数（開発Todo_単語帳_v1.0 要件E E-U2）の節目を判定する。
教材1周完了の節目は、教材の分量・周回数の廃止に伴い廃止した（開発Todo_資格試験教材分量廃止・
スケジュール統合_v1.0 D-13）。連続/累計記録日数は3種別共通のため`milestone_service_common.py`
が判定する。
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.constants.app_setting_keys import (
    MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS,
    MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS,
    VOCAB_MASTERY_STREAK,
)
from app.constants.enums import MilestoneType
from app.models.goal import Goal
from app.services import schedule_service, setting_reader, vocab_service
from app.services.milestone_service_common import PendingMilestone, threshold_milestones


def _detect_vocab_mastery_milestones(session: Session, goal: Goal) -> list[PendingMilestone]:
    """単語帳の習得用語数（その目標のすべての単語帳の合計）の節目を判定する
    （開発Todo_単語帳_v1.0 要件E E-U1・E-U2）。単語帳が1つも無い目標は何も返さない
    （`compute_goal_vocab_mastery`がtotal_cards=0を返し、閾値判定が自然に空になる）。
    """
    mastery_streak = setting_reader.get_int(session, VOCAB_MASTERY_STREAK)
    totals = vocab_service.compute_goal_vocab_mastery(session, goal.id, mastery_streak)
    return threshold_milestones(
        session,
        MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS,
        totals.mastered_cards,
        MilestoneType.VOCAB_MASTERED_TERMS,
    )


def _detect_overall_progress_milestones(session: Session, goal: Goal) -> list[PendingMilestone]:
    """目標全体の進捗率(%)の節目を判定する（スケジュール行の完了件数比率を指標とする、D-13）。"""
    overall_progress_percent = (
        schedule_service.compute_goal_completion_ratio(session, goal.id) * 100
    )
    return threshold_milestones(
        session,
        MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS,
        overall_progress_percent,
        MilestoneType.EXAM_OVERALL_PROGRESS,
    )


def detect_exam_milestones(session: Session, goal: Goal, today: dt.date) -> list[PendingMilestone]:
    """資格試験目標の節目を判定する。`today`は他種別の判定関数と形を揺らせないための
    引数で、ここでは使わない（全体進捗率・単語帳の習得用語数はいずれも日付に依存しない）。
    """
    return _detect_overall_progress_milestones(session, goal) + _detect_vocab_mastery_milestones(
        session, goal
    )
