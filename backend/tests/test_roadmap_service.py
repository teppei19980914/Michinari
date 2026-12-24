"""roadmap_service のテスト（開発Todo_道のりマップ_v1.0.md §3.3 B-02〜B-04・B-06）。

境界ケース（記録0件・ゴール当日・ゴール超過・進捗100%・各goal.status・archived_at設定済み）を
中心に検証する。算出式の根拠は§0の決定事項（U4〜U10・U16・U17）・roadmap_service.pyの
docstringを参照。
"""

import datetime as dt

from app.constants.app_setting_keys import (
    MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS,
    VOCAB_MASTERY_STREAK,
)
from app.constants.enums import (
    AiPurpose,
    ChatRole,
    DayType,
    ExamDateType,
    GoalCategory,
    GoalStatus,
    ScheduleItemStatus,
    ScheduleRevisionDecision,
    ScheduleRevisionItemKind,
    ScheduleRevisionProposalStatus,
    ScheduleRevisionTrigger,
    ScheduleUpdateSource,
)
from app.models.book import Book
from app.models.goal import ExamSubject, Goal
from app.models.record import ChatMessage, DailyRecord, ReadingLog, WorkLog
from app.models.schedule import ScheduleItem, ScheduleItemHistory
from app.models.schedule_revision import ScheduleRevisionProposal, ScheduleRevisionProposalItem
from app.models.setting import CalendarDayOverride
from app.models.work import WorkAssignment
from app.services import roadmap_service
from tests.vocab_helpers import (
    make_answer_log,
    make_card,
    make_deck,
    make_situation_card,
    set_setting,
)


def _make_goal(
    db_session,
    category=GoalCategory.EXAM,
    name="道のり検証",
    start_date=dt.date(2026, 1, 1),
    status=GoalStatus.ACTIVE,
    **overrides,
) -> Goal:
    goal = Goal(name=name, category=category, start_date=start_date, status=status, **overrides)
    db_session.add(goal)
    db_session.flush()
    return goal


def _make_subject(db_session, goal_id, exam_date, name="科目A", display_order=1) -> ExamSubject:
    subject = ExamSubject(
        goal_id=goal_id,
        name=name,
        exam_date_type=ExamDateType.FIXED,
        exam_date_fixed=exam_date,
        display_order=display_order,
    )
    db_session.add(subject)
    db_session.flush()
    return subject


def _make_schedule_item(
    db_session,
    goal_id,
    planned_start_date,
    planned_end_date,
    *,
    status=ScheduleItemStatus.NOT_STARTED,
    display_order=1,
    title="作業項目A",
) -> ScheduleItem:
    item = ScheduleItem(
        goal_id=goal_id,
        title=title,
        planned_start_date=planned_start_date,
        planned_end_date=planned_end_date,
        status=status,
        display_order=display_order,
    )
    db_session.add(item)
    db_session.flush()
    return item


def _mark_done(db_session, item: ScheduleItem, done_date: dt.date) -> None:
    """作業項目をDONEにし、完了件数比率の算出（_schedule_completion_series）が参照する
    ScheduleItemHistoryを記録する（schedule_service.compute_goal_completion_ratio・
    roadmap_service._schedule_completion_seriesと同じ前提、D-13・D-14）。"""
    item.status = ScheduleItemStatus.DONE
    db_session.add(
        ScheduleItemHistory(
            schedule_item_id=item.id,
            source=ScheduleUpdateSource.DAILY_REPORT,
            record_date=done_date,
            status=ScheduleItemStatus.DONE,
            changed_at=dt.datetime.combine(done_date, dt.time(12, 0), tzinfo=dt.UTC),
        )
    )
    db_session.flush()


def _approve_revision(db_session, goal_id, schedule_item_id, decided_at: dt.datetime) -> None:
    """承認済みのスケジュール修正（roadmap_service._replan_marksが参照する、D-08、
    PlanBaselineの代替）。"""
    proposal = ScheduleRevisionProposal(
        goal_id=goal_id,
        trigger=ScheduleRevisionTrigger.AUTO,
        record_date=decided_at.date(),
        status=ScheduleRevisionProposalStatus.RESOLVED,
    )
    db_session.add(proposal)
    db_session.flush()
    db_session.add(
        ScheduleRevisionProposalItem(
            proposal_id=proposal.id,
            schedule_item_id=schedule_item_id,
            kind=ScheduleRevisionItemKind.CHANGE,
            before_planned_start_date=dt.date(2026, 1, 1),
            before_planned_end_date=dt.date(2026, 1, 10),
            before_status=ScheduleItemStatus.NOT_STARTED,
            proposed_planned_start_date=dt.date(2026, 1, 5),
            proposed_planned_end_date=dt.date(2026, 1, 15),
            reason="遅れています",
            decision=ScheduleRevisionDecision.APPROVED,
            applied_planned_start_date=dt.date(2026, 1, 5),
            applied_planned_end_date=dt.date(2026, 1, 15),
            decided_at=decided_at,
        )
    )
    db_session.flush()


def _get_or_create_record(db_session, record_date) -> DailyRecord:
    record = db_session.query(DailyRecord).filter(DailyRecord.record_date == record_date).first()
    if record is None:
        record = DailyRecord(record_date=record_date)
        db_session.add(record)
        db_session.flush()
    return record


def _add_feedback_message(
    db_session, goal_id, record_date, purpose=AiPurpose.DAILY_FEEDBACK
) -> None:
    record = _get_or_create_record(db_session, record_date)
    db_session.add(
        ChatMessage(
            daily_record_id=record.id,
            goal_id=goal_id,
            purpose=purpose,
            role=ChatRole.ASSISTANT,
            content="フィードバック本文",
            sequence=1,
        )
    )
    db_session.flush()


# --- EXAM ---


def test_exam_roadmap_with_no_subjects_or_materials_does_not_crash(db_session):
    """境界ケース：記録0件（科目・作業項目とも未登録の下書き中の目標）。
    山頂（goal_date）が開始日自体となるため、開始日〜本日の計画線・実績線はクラッシュせず
    算出される（計画線は常に比率1.0、実績線は作業項目が無いため常に比率0.0）。
    """
    goal = _make_goal(db_session, status=GoalStatus.DRAFT)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.category == GoalCategory.EXAM
    assert roadmap.goal_date == goal.start_date
    assert roadmap.progress_ratio == 0.0
    assert roadmap.is_achieved is False
    assert all(p.ratio == 1.0 for p in roadmap.planned_points)
    assert all(p.ratio == 0.0 for p in roadmap.actual_points)
    assert roadmap.footprint_dates == []
    assert roadmap.replan_marks == []
    assert roadmap.buffer_dates == []
    assert roadmap.overrun_days is None
    assert roadmap.vocab_mastery is None  # 要件E E-U5：単語帳が無い目標は欄自体を出さない


def test_exam_roadmap_summit_date_is_latest_exam_date_across_subjects(db_session):
    """§0 U4：山頂の日付は全科目中の最も遅い有効受験日。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 6, 1), name="科目A", display_order=1)
    _make_subject(db_session, goal.id, dt.date(2026, 8, 1), name="科目B", display_order=2)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.goal_date == dt.date(2026, 8, 1)


def test_exam_roadmap_progress_ratio_reaches_100_percent_and_is_achieved(db_session):
    """境界ケース：進捗100%（全作業項目が完了、D-14）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 6, 1))
    item = _make_schedule_item(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 5))
    _mark_done(db_session, item, dt.date(2026, 1, 5))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.progress_ratio == 1.0
    assert roadmap.is_achieved is True


def test_exam_roadmap_replan_marks_include_approved_schedule_revisions(db_session):
    """§0 U10：承認済みのスケジュール修正（単位5）が目印として含まれる（D-08、
    PlanBaselineの代替）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 6, 1))
    done_item = _make_schedule_item(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 5), display_order=1
    )
    _mark_done(db_session, done_item, dt.date(2026, 1, 20))
    for order in range(2, 6):
        _make_schedule_item(
            db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 5, 31), display_order=order
        )
    _approve_revision(
        db_session, goal.id, done_item.id, dt.datetime(2026, 2, 1, 9, 0, tzinfo=dt.UTC)
    )

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 3, 1), True)

    assert [m.date for m in roadmap.replan_marks] == [dt.date(2026, 2, 1)]
    assert roadmap.replan_marks[0].ratio == 0.2  # 5件中1件完了（1/5）


def test_exam_roadmap_buffer_dates_only_include_buffer_day_type(db_session):
    """§0 U8：予備日（UI-07）は資格試験目標が対象（仕様書13.5、読書も対象）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 5))
    db_session.add(CalendarDayOverride(target_date=dt.date(2026, 1, 3), day_type=DayType.BUFFER))
    db_session.commit()

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 1), True)

    assert dt.date(2026, 1, 3) in roadmap.buffer_dates


def test_exam_roadmap_feedback_marks_from_assistant_messages(db_session):
    """§4共通：AIフィードバックを受けた日が道標として含まれる。"""
    goal = _make_goal(db_session)
    _add_feedback_message(db_session, goal.id, dt.date(2026, 1, 5))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.feedback_marks == [dt.date(2026, 1, 5)]


def test_exam_roadmap_has_no_feedback_marks_when_no_history(db_session):
    """§0 要件6：AI未設定・フィードバック履歴が無い場合は道標なしで成立する。"""
    goal = _make_goal(db_session)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.feedback_marks == []


def test_exam_roadmap_extends_past_due_date_when_overdue(db_session):
    """境界ケース：ゴール超過（受験日を過ぎてもクラッシュせず延長する）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 10))
    done_item = _make_schedule_item(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 9), display_order=1
    )
    _mark_done(db_session, done_item, dt.date(2026, 1, 15))
    _make_schedule_item(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 9), display_order=2
    )

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 20), True)

    assert roadmap.actual_points[-1].date == dt.date(2026, 1, 20)
    assert roadmap.actual_points[-1].ratio == 0.5


def test_exam_roadmap_replan_marks_skip_revision_decided_before_the_displayed_range(db_session):
    """_replan_marksの防御分岐：道のりの表示範囲（開始日以降）より前に承認された修正案は、
    series（日次の比率）に該当日が無いため目印から除外する。"""
    goal = _make_goal(db_session, start_date=dt.date(2026, 2, 1))
    _make_subject(db_session, goal.id, dt.date(2026, 6, 1))
    item = _make_schedule_item(db_session, goal.id, dt.date(2026, 2, 1), dt.date(2026, 5, 31))
    _approve_revision(db_session, goal.id, item.id, dt.datetime(2026, 1, 1, 9, 0, tzinfo=dt.UTC))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 3, 1), True)

    assert roadmap.replan_marks == []


def test_exam_roadmap_replan_marks_skip_item_with_no_decided_at(db_session):
    """_replan_marksの防御分岐：`decided_at`はDB上nullable（決定時刻も兼ねる列のため、
    モデル上はAPPROVED以外の状態も表現できる）。通常の承認フロー
    （`schedule_revision_service`）では常にdecided_atを同時に設定するため実運用では
    起こらないが、型上はNoneもありうるため、クラッシュせず目印から除外されることを
    直接確認する（通常のフローでは再現できないため、ここではモデルを直接操作する）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 6, 1))
    item = _make_schedule_item(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 5, 31))
    proposal = ScheduleRevisionProposal(
        goal_id=goal.id,
        trigger=ScheduleRevisionTrigger.AUTO,
        record_date=dt.date(2026, 2, 1),
        status=ScheduleRevisionProposalStatus.RESOLVED,
    )
    db_session.add(proposal)
    db_session.flush()
    db_session.add(
        ScheduleRevisionProposalItem(
            proposal_id=proposal.id,
            schedule_item_id=item.id,
            kind=ScheduleRevisionItemKind.CHANGE,
            before_planned_start_date=dt.date(2026, 1, 1),
            before_planned_end_date=dt.date(2026, 1, 10),
            before_status=ScheduleItemStatus.NOT_STARTED,
            proposed_planned_start_date=dt.date(2026, 1, 5),
            proposed_planned_end_date=dt.date(2026, 1, 15),
            reason="遅れています",
            decision=ScheduleRevisionDecision.APPROVED,
            applied_planned_start_date=dt.date(2026, 1, 5),
            applied_planned_end_date=dt.date(2026, 1, 15),
            decided_at=None,
        )
    )
    db_session.flush()

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 3, 1), True)

    assert roadmap.replan_marks == []


def test_exam_roadmap_handles_archived_goal_status_without_crashing(db_session):
    """状態の一貫性：archived_at設定済み・CLOSED_WITH_RESULTでもクラッシュしない。"""
    goal = _make_goal(
        db_session,
        status=GoalStatus.CLOSED_WITH_RESULT,
        archived_at=dt.datetime(2026, 2, 1, 0, 0, 0),
    )
    _make_subject(db_session, goal.id, dt.date(2026, 1, 5))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 2, 10), True)

    assert roadmap.category == GoalCategory.EXAM


# --- EXAM：overrun_days（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0、
# D-06で旧speed_service依存を廃止した際にNone固定にしてしまっていた退行の修正）---


def test_exam_roadmap_overrun_days_is_positive_when_behind_the_planned_pace(db_session):
    """計画線上で本日時点で到達しているべき比率より、実際の完了比率が低い＝遅延（正の値）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 11))  # goal_date、開始日から10日後
    for order in range(1, 11):
        _make_schedule_item(
            db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 11), display_order=order
        )

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 6), True)

    assert roadmap.progress_ratio == 0.0
    assert roadmap.overrun_days == 5.0


def test_exam_roadmap_overrun_days_is_zero_when_on_the_planned_pace(db_session):
    """計画線どおりに進んでいる＝0（13.4の順調判定）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 11))
    items = [
        _make_schedule_item(
            db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 11), display_order=order
        )
        for order in range(1, 11)
    ]
    for item in items[:5]:
        _mark_done(db_session, item, dt.date(2026, 1, 3))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 6), True)

    assert roadmap.progress_ratio == 0.5
    assert roadmap.overrun_days == 0.0


def test_exam_roadmap_overrun_days_is_negative_when_ahead_of_the_planned_pace(db_session):
    """計画線より先に進んでいる＝負の値（13.4の前倒し判定）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 11))
    items = [
        _make_schedule_item(
            db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 11), display_order=order
        )
        for order in range(1, 11)
    ]
    for item in items:
        _mark_done(db_session, item, dt.date(2026, 1, 3))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 6), True)

    assert roadmap.progress_ratio == 1.0
    assert roadmap.overrun_days == -5.0


def test_exam_roadmap_overrun_days_is_none_without_any_schedule_item(db_session):
    """境界ケース：作業項目が1件も無い目標は算出根拠が無いためNone（旧実装の
    「教材が1件も無い場合はNone」と同じ扱い）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 11))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 6), True)

    assert roadmap.overrun_days is None


def test_exam_roadmap_overrun_days_when_goal_date_is_not_after_start_date_and_not_achieved(
    db_session,
):
    """境界ケース：山頂（受験日）が開始日以前（§0 境界ケース）。完了していなければ、
    山頂日からの経過日数をそのまま遅延日数とする。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 1))  # goal_date == start_date
    _make_schedule_item(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 1))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 5), True)

    assert roadmap.overrun_days == 4.0


def test_exam_roadmap_overrun_days_when_goal_date_is_not_after_start_date_and_achieved(
    db_session,
):
    """境界ケース：山頂が開始日以前でも、既に完了していれば遅延は無い（0）。"""
    goal = _make_goal(db_session)
    _make_subject(db_session, goal.id, dt.date(2026, 1, 1))
    item = _make_schedule_item(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 1))
    _mark_done(db_session, item, dt.date(2026, 1, 1))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 5), True)

    assert roadmap.overrun_days == 0.0


# --- EXAM：用語の習得（開発Todo_単語帳_v1.0 要件E E-U5、app_settingの読み出しを伴うため
# seeded_sessionを使う） ---


def test_exam_roadmap_vocab_mastery_is_none_without_any_deck(seeded_session):
    goal = _make_goal(seeded_session)

    roadmap = roadmap_service.get_roadmap(seeded_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.vocab_mastery is None


def test_exam_roadmap_vocab_mastery_counts_mastered_and_total_across_decks(seeded_session):
    set_setting(seeded_session, VOCAB_MASTERY_STREAK, "2")
    goal = _make_goal(seeded_session)
    deck_a = make_deck(seeded_session, goal, "A")
    deck_b = make_deck(seeded_session, goal, "B")
    mastered_card = make_card(seeded_session, deck_a, term="習得済み")
    make_card(seeded_session, deck_b, term="未習得")
    make_answer_log(
        seeded_session, mastered_card, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 9)
    )
    make_answer_log(
        seeded_session, mastered_card, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 10)
    )

    roadmap = roadmap_service.get_roadmap(seeded_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.vocab_mastery is not None
    assert roadmap.vocab_mastery.total_count == 2
    assert roadmap.vocab_mastery.mastered_count == 1


def test_exam_roadmap_vocab_mastery_breaks_down_by_card_type(seeded_session):
    """「用語◯語／場面◯件」の内訳（開発Todo_単語帳_v1.0 要件F F-U9）。"""
    set_setting(seeded_session, VOCAB_MASTERY_STREAK, "1")
    goal = _make_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    mastered_term = make_card(seeded_session, deck, term="習得済み用語")
    make_card(seeded_session, deck, term="未習得用語")
    mastered_situation = make_situation_card(seeded_session, deck, term="習得済み場面")
    make_answer_log(
        seeded_session, mastered_term, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 9)
    )
    make_answer_log(
        seeded_session, mastered_situation, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 9)
    )

    roadmap = roadmap_service.get_roadmap(seeded_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.vocab_mastery is not None
    assert roadmap.vocab_mastery.term_total_count == 2
    assert roadmap.vocab_mastery.term_mastered_count == 1
    assert roadmap.vocab_mastery.situation_total_count == 1
    assert roadmap.vocab_mastery.situation_mastered_count == 1


def test_exam_roadmap_vocab_mastery_remaining_to_next_milestone(seeded_session):
    set_setting(seeded_session, VOCAB_MASTERY_STREAK, "1")
    set_setting(seeded_session, MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS, "5,10")
    goal = _make_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    for i in range(3):
        card = make_card(seeded_session, deck, term=f"用語{i}")
        make_answer_log(
            seeded_session, card, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 9)
        )

    roadmap = roadmap_service.get_roadmap(seeded_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.vocab_mastery.mastered_count == 3
    assert roadmap.vocab_mastery.remaining_to_next_milestone == 2


def test_exam_roadmap_vocab_mastery_remaining_is_none_when_all_thresholds_reached(seeded_session):
    set_setting(seeded_session, VOCAB_MASTERY_STREAK, "1")
    set_setting(seeded_session, MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS, "1,2")
    goal = _make_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    for i in range(2):
        card = make_card(seeded_session, deck, term=f"用語{i}")
        make_answer_log(
            seeded_session, card, is_correct=True, answered_at=dt.datetime(2026, 1, 1, 9)
        )

    roadmap = roadmap_service.get_roadmap(seeded_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.vocab_mastery.mastered_count == 2
    assert roadmap.vocab_mastery.remaining_to_next_milestone is None


# --- READING ---


def test_reading_roadmap_with_no_book_does_not_crash(db_session):
    """境界ケース：記録0件（書籍未登録の下書き中の目標）。"""
    goal = _make_goal(db_session, category=GoalCategory.READING, status=GoalStatus.DRAFT)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.category == GoalCategory.READING
    assert roadmap.progress_ratio == 0.0
    assert roadmap.is_achieved is False
    assert roadmap.planned_points == []
    assert roadmap.footprint_dates == []
    assert roadmap.replan_marks == []
    assert roadmap.buffer_dates == []
    assert roadmap.overrun_days is None
    assert roadmap.vocab_mastery is None  # 要件E E-U5：単語帳は資格試験専用


def _make_book(db_session, goal_id, start_date, due_date, total_pages=200) -> Book:
    book = Book(
        goal_id=goal_id,
        title="テスト書籍",
        total_pages=total_pages,
        start_date=start_date,
        due_date=due_date,
    )
    db_session.add(book)
    db_session.flush()
    return book


def _add_reading_log(db_session, book_id, record_date, current_page) -> None:
    record = _get_or_create_record(db_session, record_date)
    db_session.add(
        ReadingLog(
            daily_record_id=record.id,
            book_id=book_id,
            recall_body="想起内容",
            current_page=current_page,
        )
    )
    db_session.flush()


def test_reading_roadmap_footprint_for_page_not_entered_day(db_session):
    """§0 要件：ページ未入力の記録日は足跡として置く。"""
    goal = _make_goal(db_session, category=GoalCategory.READING)
    book = _make_book(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 3, 1))
    _add_reading_log(db_session, book.id, dt.date(2026, 1, 5), current_page=20)
    _add_reading_log(db_session, book.id, dt.date(2026, 1, 6), current_page=None)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert [p.date for p in roadmap.actual_points] == [dt.date(2026, 1, 5)]
    assert roadmap.actual_points[0].ratio == 0.1
    assert [f.date for f in roadmap.footprint_dates] == [dt.date(2026, 1, 6)]
    assert roadmap.footprint_dates[0].has_input is False


def test_reading_roadmap_progress_100_percent_when_current_page_reaches_total(db_session):
    """境界ケース：進捗100%（現在ページ＝総ページ数）。"""
    goal = _make_goal(db_session, category=GoalCategory.READING)
    book = _make_book(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 3, 1), total_pages=100
    )
    _add_reading_log(db_session, book.id, dt.date(2026, 2, 1), current_page=100)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 2, 5), True)

    assert roadmap.progress_ratio == 1.0
    assert roadmap.is_achieved is True


def test_reading_roadmap_planned_points_stay_at_1_past_goal_date(db_session):
    """境界ケース：ゴール当日・ゴール超過でも計画線がクラッシュせず1.0のまま延長する。"""
    goal = _make_goal(db_session, category=GoalCategory.READING)
    _make_book(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 10))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 15), True)

    assert roadmap.planned_points[-1].date == dt.date(2026, 1, 15)
    assert roadmap.planned_points[-1].ratio == 1.0
    on_goal_date = next(p for p in roadmap.planned_points if p.date == dt.date(2026, 1, 10))
    assert on_goal_date.ratio == 1.0


def test_reading_roadmap_has_no_schedule_status_or_replan_marks(db_session):
    """§0 U7・U10：読書は進捗状態の新設・道の引き直し目印とも対象外。"""
    goal = _make_goal(db_session, category=GoalCategory.READING)
    _make_book(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 3, 1))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 10), True)

    assert roadmap.replan_marks == []
    assert roadmap.overrun_days is None


def test_reading_roadmap_buffer_dates_included(db_session):
    """§0 U8訂正（2026-10-30）：予備日（UI-07）は仕様書13.5のとおり読書目標も対象。"""
    goal = _make_goal(db_session, category=GoalCategory.READING)
    _make_book(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 3, 1))
    db_session.add(CalendarDayOverride(target_date=dt.date(2026, 1, 3), day_type=DayType.BUFFER))
    db_session.commit()

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 1, 1), True)

    assert dt.date(2026, 1, 3) in roadmap.buffer_dates


# --- WORK ---


def _make_work_assignment(db_session, goal_id, start_date=dt.date(2026, 1, 1)) -> WorkAssignment:
    assignment = WorkAssignment(goal_id=goal_id, expected_content="案件内容", start_date=start_date)
    db_session.add(assignment)
    db_session.flush()
    return assignment


def _add_work_log(db_session, work_assignment_id, record_date) -> None:
    record = _get_or_create_record(db_session, record_date)
    db_session.add(
        WorkLog(daily_record_id=record.id, work_assignment_id=work_assignment_id, body="業務内容")
    )
    db_session.flush()


def test_work_roadmap_with_no_assignment_does_not_crash(db_session):
    """境界ケース：記録0件（案件情報未登録の下書き中の目標）。"""
    goal = _make_goal(db_session, category=GoalCategory.WORK, status=GoalStatus.DRAFT)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 4, 1), True)

    assert roadmap.category == GoalCategory.WORK
    assert roadmap.footprint_dates == []
    assert roadmap.planned_points == []
    assert roadmap.actual_points == []
    assert roadmap.replan_marks == []
    assert roadmap.buffer_dates == []
    assert roadmap.overrun_days is None
    assert roadmap.vocab_mastery is None  # 要件E E-U5：単語帳は資格試験専用


def test_work_roadmap_period_is_current_semiannual_range(db_session):
    """§0 U9：道の起点・終点は現評価期間（H1=3〜8月）。"""
    goal = _make_goal(db_session, category=GoalCategory.WORK)
    _make_work_assignment(db_session, goal.id)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 4, 1), True)

    assert roadmap.start_date == dt.date(2026, 3, 1)
    assert roadmap.goal_date == dt.date(2026, 8, 31)


def test_work_roadmap_footprints_are_recorded_days_within_period(db_session):
    """§0 要件：記録した日を足跡として積み上げる。"""
    goal = _make_goal(db_session, category=GoalCategory.WORK)
    assignment = _make_work_assignment(db_session, goal.id)
    _add_work_log(db_session, assignment.id, dt.date(2026, 4, 5))
    _add_work_log(db_session, assignment.id, dt.date(2026, 4, 6))

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 4, 10), True)

    assert [f.date for f in roadmap.footprint_dates] == [dt.date(2026, 4, 5), dt.date(2026, 4, 6)]
    assert all(f.has_input for f in roadmap.footprint_dates)


def test_work_roadmap_is_achieved_on_the_last_day_of_the_period(db_session):
    """境界ケース：ゴール当日（評価期間の最終日）は達成扱い。"""
    goal = _make_goal(db_session, category=GoalCategory.WORK)
    _make_work_assignment(db_session, goal.id)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 8, 31), True)

    assert roadmap.progress_ratio == 1.0
    assert roadmap.is_achieved is True


def test_work_roadmap_has_no_planned_or_actual_points(db_session):
    """§0 U17：仕事目標には進捗量の概念が無いため計画線・実績線を描かない。"""
    goal = _make_goal(db_session, category=GoalCategory.WORK)
    _make_work_assignment(db_session, goal.id)

    roadmap = roadmap_service.get_roadmap(db_session, goal, dt.date(2026, 4, 1), True)

    assert roadmap.planned_points == []
    assert roadmap.actual_points == []


# --- resolve_work_period / compute_elapsed_ratio ---


def test_compute_elapsed_ratio_clamps_between_0_and_1():
    assert (
        roadmap_service.compute_elapsed_ratio(
            dt.date(2026, 3, 1), dt.date(2026, 8, 31), dt.date(2026, 3, 1)
        )
        == 0.0
    )
    assert (
        roadmap_service.compute_elapsed_ratio(
            dt.date(2026, 3, 1), dt.date(2026, 8, 31), dt.date(2026, 8, 31)
        )
        == 1.0
    )


def test_compute_elapsed_ratio_handles_zero_length_period():
    same_day = dt.date(2026, 1, 1)
    assert roadmap_service.compute_elapsed_ratio(same_day, same_day, same_day) == 1.0


# --- 内部ヘルパーの防御分岐（date_from > date_to・空系列等） ---


def test_date_range_returns_empty_when_from_is_after_to():
    assert roadmap_service._date_range(dt.date(2026, 1, 2), dt.date(2026, 1, 1)) == []


def test_schedule_completion_series_all_zero_when_goal_has_no_schedule_items(db_session):
    """作業項目が1件も無い目標は全日0.0（D-14、旧_ratio_seriesのtotal_work<=0と同じ防御）。"""
    goal = _make_goal(db_session)

    series = roadmap_service._schedule_completion_series(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 5)
    )

    assert series == dict.fromkeys(
        [dt.date(2026, 1, 1 + i) for i in range(5)],
        0.0,
    )


def test_schedule_completion_series_empty_when_from_is_after_to(db_session):
    goal = _make_goal(db_session)

    series = roadmap_service._schedule_completion_series(
        db_session, goal.id, dt.date(2026, 1, 2), dt.date(2026, 1, 1)
    )

    assert series == {}


def test_schedule_completion_series_holds_the_ratio_after_the_done_date(db_session):
    """完了日以降は比率を保持するステップ関数になること（旧_extend_to_rangeの「最後の値を
    保持」と同じ考え方）。"""
    goal = _make_goal(db_session)
    item = _make_schedule_item(db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 3))
    _mark_done(db_session, item, dt.date(2026, 1, 3))

    series = roadmap_service._schedule_completion_series(
        db_session, goal.id, dt.date(2026, 1, 1), dt.date(2026, 1, 5)
    )

    assert series[dt.date(2026, 1, 1)] == 0.0
    assert series[dt.date(2026, 1, 2)] == 0.0
    assert series[dt.date(2026, 1, 3)] == 1.0
    assert series[dt.date(2026, 1, 4)] == 1.0
    assert series[dt.date(2026, 1, 5)] == 1.0
