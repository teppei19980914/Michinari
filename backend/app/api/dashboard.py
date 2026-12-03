"""ダッシュボードのAPI（仕様書6.1 SC-01、実装フェーズ分割計画書Phase6）。

Phase2〜5で実装・テスト済みのサービス（cycle_service・quota_service・speed_service・
threshold_service・metrics_service・slot_service・calendar_service・material_service）を
呼び出して組み立てるだけの薄い層。新たな業務ロジックはここに書かない（データ構造編8.1
「api層: 業務ロジックの記述」禁止）。

目標単位の集計値（全体進捗率・完了予測日との乖離）は、ロジック・プロンプト編13.2が
定める「教材ごとの値の平均を目標単位の参考値として表示する」という考え方を、
完了予測日の乖離にも同様に適用したもの（教材ごとの単位・締切が異なり単純合算できない
ため）。残日数は目標配下の試験科目のうち最も近い受験日までの日数とする。
"""

import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.books import serialize_book
from app.api.work import serialize_work_assignment
from app.constants.app_setting_keys import DASHBOARD_REPORT_RATE_WINDOW_DAYS
from app.constants.enums import GoalCategory
from app.database import get_db
from app.models.goal import Goal
from app.models.material import Material
from app.models.record import WeeklySummary
from app.schemas.dashboard import (
    DashboardRead,
    GoalCardRead,
    GoalQuizCountRead,
    GoalStatsRead,
    MaterialSpeedRead,
    OnThisDayRead,
    TodayQuotaEntryRead,
    WeeklyDigestRead,
)
from app.services import (
    ai_context_common,
    calendar_service,
    cycle_service,
    goal_service,
    material_service,
    metrics_service,
    on_this_day_service,
    quiz_service,
    quota_service,
    record_service_common,
    record_service_exam,
    roadmap_service,
    schedule_revision_service,
    setting_reader,
    settings_service,
    slot_service,
    speed_service,
    threshold_service,
)
from app.services.speed_service import EffectiveSpeed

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

    新規の重い算出は行わず、既存のprogress_rate（EXAMは教材平均、READINGは書籍の派生値）を
    再利用する。WORKのみ進捗量の概念が無いため、現評価期間に対する経過日数の割合を使う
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
    materials: list[Material],
    today: dt.date,
    today_day_type,
    treat_holiday_as_buffer: bool,
    report_rate_window_days: int,
    effective_speed_by_material: dict[int, EffectiveSpeed | None],
) -> tuple[GoalCardRead, GoalStatsRead]:
    """1目標分の目標カード・統計サマリを組み立てる（材料ごとの計算を1回ずつ行い使い回す、
    CLAUDE.md パフォーマンスチェック: N+1禁止）。
    """
    progresses = {m.id: cycle_service.get_material_progress(session, m) for m in materials}
    quotas = {
        m.id: quota_service.compute_material_quota(session, goal, m, today, treat_holiday_as_buffer)
        for m in materials
    }
    forecasts = {
        m.id: speed_service.compute_forecast_date(
            session, goal, m, materials, today, treat_holiday_as_buffer
        )
        for m in materials
    }
    for material in materials:
        effective_speed_by_material[material.id] = speed_service.compute_effective_speed(
            session, material, progresses[material.id].current_cycle
        )

    progress_rate = metrics_service.compute_goal_overall_progress_rate(materials, progresses)
    deviations = [
        forecast.overrun_days
        for forecast in forecasts.values()
        if forecast.overrun_days is not None
    ]
    forecast_deviation_days = sum(deviations) / len(deviations) if deviations else None

    has_warning = any(
        threshold_service.check_warning(session, m.id, today, today_day_type, quotas[m.id])
        for m in materials
    )
    has_forced_replan = any(
        threshold_service.check_forced_replan(session, forecasts[m.id].overrun_days)
        for m in materials
    )

    card = GoalCardRead(
        goal_id=goal.id,
        goal_name=goal.name,
        category=goal.category,
        progress_rate=progress_rate,
        remaining_days=_goal_remaining_days(goal, today),
        forecast_deviation_days=forecast_deviation_days,
        has_warning=has_warning,
        has_forced_replan=has_forced_replan,
        roadmap_overrun_days=(
            forecast_deviation_days if goal.category == GoalCategory.EXAM else None
        ),
    )

    material_speeds = [
        MaterialSpeedRead(
            material_id=material.id,
            material_name=material.name,
            unit_label=material.unit_label,
            speed=(
                effective_speed_by_material[material.id].speed
                if effective_speed_by_material[material.id] is not None
                else None
            ),
        )
        for material in materials
    ]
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
        material_speeds=material_speeds,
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


def _build_today_quota(
    session: Session,
    today: dt.date,
    materials_by_id: dict[int, Material],
    effective_speed_by_material: dict[int, EffectiveSpeed | None],
) -> list[TodayQuotaEntryRead]:
    """材料情報はmaterials_by_id（呼び出し側で目標一覧を辿る際に一括収集済み）から引く。
    1件ずつDBへ問い合わせない（CLAUDE.md パフォーマンスチェック: N+1禁止）。
    """
    entries = []
    for item in record_service_exam.compute_daily_quota(session, today):
        material = materials_by_id[item.material_id]
        effective_speed = effective_speed_by_material.get(item.material_id)
        target_minutes = (
            item.daily_quota / effective_speed.speed * 60
            if effective_speed is not None and effective_speed.speed > 0
            else None
        )
        entries.append(
            TodayQuotaEntryRead(
                material_id=item.material_id,
                material_name=item.material_name,
                current_cycle=item.current_cycle,
                planned_cycles=item.planned_cycles,
                daily_quota=item.daily_quota,
                unit_label=material.unit_label,
                target_minutes=target_minutes,
                goal_id=item.goal_id,
                goal_name=item.goal_name,
            )
        )
    return entries


@router.get("/dashboard", response_model=DashboardRead)
def get_dashboard(session: Session = Depends(get_db)) -> DashboardRead:
    today = goal_service.resolve_today(session)
    treat_holiday_as_buffer = goal_service.resolve_treat_holiday_as_buffer(session)
    today_day_type = calendar_service.resolve_day_type(session, today, treat_holiday_as_buffer)
    report_rate_window_days = setting_reader.get_int(session, DASHBOARD_REPORT_RATE_WINDOW_DAYS)
    today_record = record_service_common.get_daily_record(session, today)

    active_goals = ai_context_common.list_active_goals(session)
    goal_ids_with_pending_revision = schedule_revision_service.list_goal_ids_with_pending_proposal(
        session, [goal.id for goal in active_goals]
    )
    effective_speed_by_material: dict[int, EffectiveSpeed | None] = {}
    materials_by_id: dict[int, Material] = {}

    goal_cards: list[GoalCardRead] = []
    goal_stats: list[GoalStatsRead] = []
    for goal in active_goals:
        materials = material_service.list_active_materials(goal)
        materials_by_id.update({m.id: m for m in materials})
        card, stats = _build_goal_card_and_stats(
            session,
            goal,
            materials,
            today,
            today_day_type,
            treat_holiday_as_buffer,
            report_rate_window_days,
            effective_speed_by_material,
        )
        if goal.category == GoalCategory.READING and goal.book is not None:
            # 読書目標は残日数・ページ進捗（任意）を書籍の派生値で表示する（要件定義書R-71）。
            # 完了予測日との乖離・警告・強制リプランは対象外（EXAM専用の計画管理のため）。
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

    today_quota = _build_today_quota(session, today, materials_by_id, effective_speed_by_material)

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
        today_quota=today_quota,
        available_slot_names=available_slot_names,
        has_ever_reported_record=record_service_common.has_any_reported_record(session),
        weekly_digests=weekly_digests,
        show_reminder_onboarding_prompt=reminder_onboarding_flags.show_reminder_onboarding_prompt,
        show_reminder_autostart_banner=reminder_onboarding_flags.show_reminder_autostart_banner,
        today_quiz_counts=today_quiz_counts,
        on_this_day=on_this_day,
    )
