"""ダッシュボードのAPI（仕様書6.1 SC-01、実装フェーズ分割計画書Phase6）。

Phase2〜5で実装・テスト済みのサービス（metrics_service・slot_service・calendar_service・
material_service・schedule_service）を呼び出して組み立てるだけの薄い層。新たな業務ロジックは
ここに書かない（データ構造編8.1「api層: 業務ロジックの記述」禁止）。

目標単位の全体進捗率は、教材分量の廃止に伴い作業項目（ScheduleItem）の完了件数比率
（schedule_service.compute_goal_completion_ratio）で算出する（開発Todo_資格試験教材分量
廃止・スケジュール統合_v1.0 D-11・D-14）。完了予測日との乖離・警告・強制リプランは
算出根拠（速度・ノルマ）ごと廃止した（D-06）。残日数は目標配下の試験科目のうち
最も近い受験日までの日数とする。
"""

import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.books import serialize_book
from app.api.work import serialize_work_assignment
from app.constants.app_setting_keys import DASHBOARD_LAYOUT_CARDS, DASHBOARD_REPORT_RATE_WINDOW_DAYS
from app.constants.enums import GoalCategory
from app.database import get_db
from app.models.goal import Goal
from app.models.record import WeeklySummary
from app.schemas.dashboard import (
    DashboardRead,
    GoalCardRead,
    GoalQuizCountRead,
    GoalStatsRead,
    OnThisDayRead,
    TodayScheduleItemRead,
    WeeklyDigestRead,
)
from app.services import (
    ai_context_common,
    calendar_service,
    goal_service,
    material_service,
    metrics_service,
    on_this_day_service,
    quiz_service,
    record_service_common,
    roadmap_service,
    schedule_revision_service,
    schedule_service,
    setting_reader,
    settings_service,
    slot_service,
)

router = APIRouter(tags=["dashboard"])


def _goal_remaining_days(goal: Goal, today: dt.date) -> int | None:
    if not goal.exam_subjects:
        return None
    nearest = min(material_service.effective_exam_date(s) for s in goal.exam_subjects)
    return (nearest - today).days


def _resolve_roadmap_summary(
    category: GoalCategory, progress_rate: float | None, today: dt.date
) -> tuple[float | None, bool]:
    """道のりマップ縮小版向けの進捗比率・達成フラグ（開発Todo_道のりマップ_v1.0.md §0 U15）。

    新規の重い算出は行わず、既存のprogress_rate（EXAMは作業項目の完了件数比率、READINGは
    書籍の派生値）を再利用する。WORKのみ進捗量の概念が無いため、現評価期間に対する
    経過日数の割合を使う
    （roadmap_serviceの_work_roadmapと同じ算出、CLAUDE.md DRYの原則）。
    """
    if category == GoalCategory.WORK:
        start_date, goal_date = roadmap_service.resolve_work_period(today)
        ratio = roadmap_service.compute_elapsed_ratio(start_date, goal_date, today)
        return ratio, today >= goal_date
    is_achieved = progress_rate is not None and progress_rate >= 1.0
    return progress_rate, is_achieved


def _build_goal_card_and_stats(
    session: Session,
    goal: Goal,
    today: dt.date,
    treat_holiday_as_buffer: bool,
    report_rate_window_days: int,
) -> tuple[GoalCardRead, GoalStatsRead]:
    """1目標分の目標カード・統計サマリを組み立てる。

    全体進捗率は作業項目（ScheduleItem）の完了件数比率（D-14と同じ算出、CLAUDE.md DRYの
    原則）。READING/WORKは呼び出し側でprogress_rateを上書き・対象外にするため、ここでは
    EXAMのみ算出する（元々READING/WORKはschedule_item自体を持たないため0.0になってしまい
    「対象外」の意味が失われるのを避ける）。
    """
    progress_rate = (
        schedule_service.compute_goal_completion_ratio(session, goal.id)
        if goal.category == GoalCategory.EXAM
        else None
    )

    card = GoalCardRead(
        goal_id=goal.id,
        goal_name=goal.name,
        category=goal.category,
        progress_rate=progress_rate,
        remaining_days=_goal_remaining_days(goal, today),
    )

    stats = GoalStatsRead(
        goal_id=goal.id,
        goal_name=goal.name,
        consecutive_report_days=metrics_service.compute_consecutive_report_days(
            session, goal, today, treat_holiday_as_buffer
        ),
        recent_report_rate=metrics_service.compute_recent_report_rate(
            session, goal, today, report_rate_window_days
        ),
        buffer_usage_rate=metrics_service.compute_buffer_usage_rate(
            session, goal, today, treat_holiday_as_buffer
        ),
    )
    return card, stats


def _build_weekly_digest(session: Session, goal: Goal, today: dt.date) -> WeeklyDigestRead:
    """先週のまとめ（仕様書6.1、S-4 4-4）。AI週次要約（is_anonymized=False）があれば
    その本文を、無ければ非AI集計へフォールバックする。AI呼び出しは行わない
    （既存のweekly_summary_service.run_retroactive_generationが起動時に生成済みの
    ものをDBから読むだけの軽量な処理のため、GET /dashboardに含めても初期表示の
    性能要件を損なわない）。
    """
    week_start, week_end = metrics_service.resolve_last_week_range(today)
    ai_summary = (
        session.query(WeeklySummary)
        .filter(
            WeeklySummary.goal_id == goal.id,
            WeeklySummary.week_start_date == week_start,
            WeeklySummary.is_anonymized.is_(False),
        )
        .first()
    )
    if ai_summary is not None:
        return WeeklyDigestRead(
            goal_id=goal.id,
            goal_name=goal.name,
            week_start_date=week_start,
            week_end_date=week_end,
            ai_summary_text=ai_summary.summary_body,
            recorded_days=0,
            total_minutes=None,
        )
    record_summary = metrics_service.compute_weekly_record_summary(
        session, goal, week_start, week_end
    )
    return WeeklyDigestRead(
        goal_id=goal.id,
        goal_name=goal.name,
        week_start_date=week_start,
        week_end_date=week_end,
        ai_summary_text=None,
        recorded_days=record_summary.recorded_days,
        total_minutes=record_summary.total_minutes,
    )


def _build_today_schedule_items(
    session: Session, today: dt.date, exam_goal_ids: set[int]
) -> list[TodayScheduleItemRead]:
    """本日のノルマ（D-03。数量ではなく作業項目のうち本日の報告対象になる行の一覧とする）。
    判定は`GET /records/{date}/schedule-items`と同じ`list_schedule_items_for_report`を
    再利用する（CLAUDE.md DRYの原則）。対象は資格試験目標のみ（読書・仕事は書籍・案件カード
    側で進捗を表示するため対象外、旧compute_daily_quotaと同じ絞り込み）。
    """
    if not exam_goal_ids:
        return []
    entries = []
    for goal_items in schedule_service.list_schedule_items_for_report(session, today):
        if goal_items.goal_id not in exam_goal_ids:
            continue
        for item in goal_items.items:
            if not item.default_visible:
                continue
            entries.append(
                TodayScheduleItemRead(
                    schedule_item_id=item.id,
                    title=item.title,
                    planned_start_date=item.planned_start_date,
                    planned_end_date=item.planned_end_date,
                    status=item.status,
                    goal_id=goal_items.goal_id,
                    goal_name=goal_items.goal_name,
                )
            )
    return entries


@router.get("/dashboard", response_model=DashboardRead)
def get_dashboard(session: Session = Depends(get_db)) -> DashboardRead:
    today = goal_service.resolve_today(session)
    treat_holiday_as_buffer = goal_service.resolve_treat_holiday_as_buffer(session)
    today_day_type = calendar_service.resolve_day_type(session, today, treat_holiday_as_buffer)
    report_rate_window_days = setting_reader.get_int(session, DASHBOARD_REPORT_RATE_WINDOW_DAYS)
    layout_cards = setting_reader.get_json(session, DASHBOARD_LAYOUT_CARDS)
    today_record = record_service_common.get_daily_record(session, today)

    active_goals = ai_context_common.list_active_goals(session)
    goal_ids_with_pending_revision = schedule_revision_service.list_goal_ids_with_pending_proposal(
        session, [goal.id for goal in active_goals]
    )

    goal_cards: list[GoalCardRead] = []
    goal_stats: list[GoalStatsRead] = []
    for goal in active_goals:
        card, stats = _build_goal_card_and_stats(
            session,
            goal,
            today,
            treat_holiday_as_buffer,
            report_rate_window_days,
        )
        if goal.category == GoalCategory.READING and goal.book is not None:
            # 読書目標は残日数・ページ進捗（任意）を書籍の派生値で表示する（要件定義書R-71）。
            book_read = serialize_book(session, goal.book)
            card = card.model_copy(
                update={
                    "progress_rate": book_read.progress_rate,
                    "remaining_days": book_read.remaining_days,
                    "book": book_read,
                }
            )
        if goal.category == GoalCategory.WORK and goal.work_assignment is not None:
            # 仕事目標はprogress_rate・remaining_days等を対象外のまま（materials・
            # exam_subjectsを持たないため元々None）、work_assignmentのみ付与する
            # （要件定義書R-74、実装フェーズ分割計画書Phase23）。
            card = card.model_copy(
                update={
                    "work_assignment": serialize_work_assignment(session, goal.work_assignment),
                }
            )
        roadmap_progress_ratio, roadmap_is_achieved = _resolve_roadmap_summary(
            goal.category, card.progress_rate, today
        )
        card = card.model_copy(
            update={
                "roadmap_progress_ratio": roadmap_progress_ratio,
                "roadmap_is_achieved": roadmap_is_achieved,
                "has_pending_schedule_revision": goal.id in goal_ids_with_pending_revision,
            }
        )
        goal_cards.append(card)
        goal_stats.append(stats)

    weekly_digests = [_build_weekly_digest(session, goal, today) for goal in active_goals]

    # 今日の復習は資格試験目標に限る（仕様変更2026-12-03）。目標ごとの件数を返し、
    # ダッシュボードは選択中の目標分のみを表示する（他の目標別項目と同じ設計）。
    today_quiz_counts = [
        GoalQuizCountRead(
            goal_id=goal.id, count=len(quiz_service.get_due_questions(session, today, goal.id))
        )
        for goal in active_goals
        if goal.category == GoalCategory.EXAM
    ]

    exam_goal_ids = {goal.id for goal in active_goals if goal.category == GoalCategory.EXAM}
    today_schedule_items = _build_today_schedule_items(session, today, exam_goal_ids)

    slots_by_weekday = slot_service.group_slots_by_weekday(slot_service.get_active_slots(session))
    available_slot_names = [slot.name for slot in slots_by_weekday.get(today.weekday(), [])]

    reminder_onboarding_flags = settings_service.resolve_reminder_onboarding_flags(session)
    on_this_day_entry = on_this_day_service.build_on_this_day_entry(session, today)
    on_this_day = (
        OnThisDayRead(
            record_date=on_this_day_entry.record_date,
            goal_id=on_this_day_entry.goal_id,
            goal_name=on_this_day_entry.goal_name,
            category=on_this_day_entry.category,
            excerpt=on_this_day_entry.excerpt,
            months_ago=on_this_day_entry.months_ago,
        )
        if on_this_day_entry is not None
        else None
    )

    return DashboardRead(
        logical_date=today,
        record_state=record_service_common.resolve_record_state(today_record),
        today_day_type=today_day_type,
        report_rate_window_days=report_rate_window_days,
        goal_cards=goal_cards,
        goal_stats=goal_stats,
        today_schedule_items=today_schedule_items,
        available_slot_names=available_slot_names,
        has_ever_reported_record=record_service_common.has_any_reported_record(session),
        weekly_digests=weekly_digests,
        show_reminder_onboarding_prompt=reminder_onboarding_flags.show_reminder_onboarding_prompt,
        show_reminder_autostart_banner=reminder_onboarding_flags.show_reminder_autostart_banner,
        today_quiz_counts=today_quiz_counts,
        on_this_day=on_this_day,
        layout_cards=layout_cards,
    )
