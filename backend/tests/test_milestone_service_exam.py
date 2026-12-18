"""milestone_service_exam のテスト（開発Todo_節目のお祝い_v1.0 §3.3 B-07、
開発Todo_単語帳_v1.0 要件E）。"""

import datetime as dt

from app.constants.app_setting_keys import (
    MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS,
    MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS,
    VOCAB_MASTERY_STREAK,
)
from app.constants.enums import GoalCategory, GoalStatus, MilestoneType, ScheduleItemStatus
from app.models.goal import Goal
from app.models.schedule import ScheduleItem
from app.models.setting import AppSetting
from app.services import milestone_service_exam as svc
from tests.vocab_helpers import make_answer_log, make_card, make_deck


def _make_goal(db_session, start_date=dt.date(2026, 1, 1)):
    goal = Goal(
        name="資格節目検証",
        category=GoalCategory.EXAM,
        start_date=start_date,
        status=GoalStatus.ACTIVE,
    )
    db_session.add(goal)
    db_session.flush()
    return goal


def _make_schedule_item(db_session, goal_id, *, status=ScheduleItemStatus.NOT_STARTED, **overrides):
    defaults = dict(
        goal_id=goal_id,
        title="作業項目A",
        planned_start_date=dt.date(2026, 1, 1),
        planned_end_date=dt.date(2026, 1, 10),
        status=status,
        display_order=1,
    )
    defaults.update(overrides)
    item = ScheduleItem(**defaults)
    db_session.add(item)
    db_session.flush()
    return item


def _set_threshold(session, key, value):
    row = session.get(AppSetting, key)
    row.value = value


def test_detect_exam_milestones_returns_empty_without_active_materials(seeded_session):
    goal = _make_goal(seeded_session)

    assert svc.detect_exam_milestones(seeded_session, goal, dt.date(2026, 1, 10)) == []


def test_detect_exam_milestones_reports_overall_progress_threshold(seeded_session):
    """全体進捗率はスケジュール行のDONE件数比率で判定する（D-13）。"""
    _set_threshold(seeded_session, MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS, "25,50,75")
    goal = _make_goal(seeded_session)
    for i in range(5):
        status = ScheduleItemStatus.DONE if i < 3 else ScheduleItemStatus.NOT_STARTED
        _make_schedule_item(seeded_session, goal.id, status=status, display_order=i + 1)

    pending = svc.detect_exam_milestones(seeded_session, goal, dt.date(2026, 1, 1))

    keys = {
        p.milestone_key for p in pending if p.milestone_type == MilestoneType.EXAM_OVERALL_PROGRESS
    }
    assert keys == {"25", "50"}


def test_detect_exam_milestones_reports_vocab_mastered_terms_threshold(seeded_session):
    """開発Todo_単語帳_v1.0 要件E E-U2：単語帳の習得用語数（全単語帳の合計）の節目。"""
    _set_threshold(seeded_session, MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS, "1,3")
    _set_threshold(seeded_session, VOCAB_MASTERY_STREAK, "1")
    goal = _make_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    make_answer_log(seeded_session, card, is_correct=True, answered_at=dt.datetime(2026, 1, 1))

    pending = svc.detect_exam_milestones(seeded_session, goal, dt.date(2026, 1, 1))

    keys = {
        p.milestone_key for p in pending if p.milestone_type == MilestoneType.VOCAB_MASTERED_TERMS
    }
    assert keys == {"1"}


def test_detect_exam_milestones_detects_vocab_mastery_even_without_any_material(seeded_session):
    """教材が0件（単語帳のみの下書き中の目標）でも、単語帳の習得判定は行われること。"""
    _set_threshold(seeded_session, MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS, "1")
    _set_threshold(seeded_session, VOCAB_MASTERY_STREAK, "1")
    goal = _make_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    make_answer_log(seeded_session, card, is_correct=True, answered_at=dt.datetime(2026, 1, 1))

    pending = svc.detect_exam_milestones(seeded_session, goal, dt.date(2026, 1, 1))

    assert {(p.milestone_type, p.milestone_key) for p in pending} == {
        (MilestoneType.VOCAB_MASTERED_TERMS, "1")
    }


def test_detect_exam_milestones_vocab_mastery_is_empty_without_any_deck(seeded_session):
    goal = _make_goal(seeded_session)

    assert svc.detect_exam_milestones(seeded_session, goal, dt.date(2026, 1, 1)) == []
