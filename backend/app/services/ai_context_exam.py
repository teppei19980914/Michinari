"""AIプロンプトへ注入する変数の組み立て（資格試験目標、設計書 ロジック・プロンプト編
17.2〜17.5）。共通処理は`ai_context_common.py`を参照（実装フェーズ分割計画書S01、
`ai_context_service.py`からの分割）。
"""

import datetime as dt
from collections import defaultdict

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.prompt_builder import DatedLogEntry, MaterialStatusEntry
from app.constants.app_setting_keys import SCHEDULE_REVISION_DESCRIPTION_MAX_CHARS_IN_PROMPT
from app.constants.enums import (
    ExamResultType,
    GoalCategory,
    GoalStatus,
    Granularity,
    RecordState,
    ScheduleRevisionDecision,
)
from app.models.goal import Goal
from app.models.material import Material
from app.models.record import DailyGoalDiary, DailyRecord, StudyLog
from app.models.schedule import ScheduleItem
from app.models.schedule_revision import ScheduleRevisionProposal, ScheduleRevisionProposalItem
from app.services import material_service, metrics_service, schedule_service, setting_reader
from app.services.ai_context_common import _format_days_remaining
from app.services.record_service_exam import DiaryEntryItem, StudyLogItem

#: 総括レポート向けの月次集約粒度（ロジック・プロンプト編17.5「{{quality_trend}}:
#: 品質指標の推移（記録日別、月次集約）」）。
_RETROSPECTIVE_QUALITY_GRANULARITY = Granularity.MONTH

#: 受験結果の表記（AIプロンプトのデータ部分へ差し込む生成テキスト。frontendのja.jsonとは
#: 別）。末尾に追記する応答言語の指示（`orchestration._append_language_directive`）だけでは
#: この箇所のような列挙型ラベルは翻訳されないため、`display.locale`に応じて辞書ごと切り替える
#: （2026-10-09の設計検討、日英i18n対応）。この対応は列挙型ラベル（本辞書）のみが対象で、
#: 周辺の自由文言（「未登録」「氏名:」等）は未対応（既知の制限、スコープ外として確認済み）。
_EXAM_RESULT_LABELS_JA = {
    ExamResultType.PASS: "合格",
    ExamResultType.FAIL: "不合格",
    ExamResultType.PENDING: "未判定",
}
_EXAM_RESULT_LABELS_EN = {
    ExamResultType.PASS: "pass",
    ExamResultType.FAIL: "fail",
    ExamResultType.PENDING: "pending",
}


def list_active_exam_goals(session: Session) -> list[Goal]:
    """進行中（ACTIVE）の資格試験目標一覧を取得する。

    本ファイルの build_goal_summary 等はいずれも試験科目・教材・スロットを前提とした
    資格試験用プロンプト（DAILY_FEEDBACK、AiPurpose.DAILY_FEEDBACK）の変数組み立てに
    特化しているため、読書目標（category=READING）を含めると「試験科目未登録」といった
    誤った文脈が混入する。読書用プロンプト（DAILY_FEEDBACK_READING）はPhase16で別途
    実装するため、本関数はそちらには使用しない。
    """
    return (
        session.query(Goal)
        .filter(Goal.status == GoalStatus.ACTIVE, Goal.category == GoalCategory.EXAM)
        .order_by(Goal.id)
        .all()
    )


def list_active_materials(goals: list[Goal]) -> list[Material]:
    """指定した目標群に属する有効な教材一覧を取得する。"""
    return [material for goal in goals for material in goal.materials if material.is_active]


def _fetch_study_log_rows(
    session: Session, material_ids: list[int], period_start: dt.date, period_end: dt.date
):
    """[period_start, period_end]内の教材別実績の生クエリ結果（build_week_logs_text・
    build_recent_study_entriesで共通利用、CLAUDE.md DRYの原則）。整形方法は呼び出し側に委ねる。
    """
    return (
        session.query(DailyRecord.record_date, StudyLog.material_id, StudyLog.minutes_spent)
        .join(StudyLog, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id.in_(material_ids),
            DailyRecord.record_date >= period_start,
            DailyRecord.record_date <= period_end,
        )
        .order_by(DailyRecord.record_date)
        .all()
    )


def _fetch_diary_rows(session: Session, goal_id: int, period_start: dt.date, period_end: dt.date):
    """[period_start, period_end]内の確定済み日記の生クエリ結果（build_week_diaries_text・
    build_recent_study_entriesで共通利用、CLAUDE.md DRYの原則）。整形方法は呼び出し側に委ねる。
    """
    return (
        session.query(
            DailyRecord.record_date, DailyGoalDiary.diary_body, DailyGoalDiary.diary_learned
        )
        .join(DailyGoalDiary, DailyGoalDiary.daily_record_id == DailyRecord.id)
        .filter(
            DailyGoalDiary.goal_id == goal_id,
            DailyRecord.record_date >= period_start,
            DailyRecord.record_date <= period_end,
            DailyRecord.exam_record_state == RecordState.REPORTED,
        )
        .order_by(DailyRecord.record_date)
        .all()
    )


def build_diary_text(entries: list[DiaryEntryItem], goals: list[Goal]) -> tuple[str, str]:
    """{{diary_body}}/{{diary_learned}}: 複数目標分の日記エントリを1本の文字列に整形する
    （17.2）。内容のある目標が2件以上のときのみ`■ 目標名`見出しを付けて結合し、1件のみ
    なら見出しなしでそのまま返す（既存の単一目標運用時のプロンプト出力を変えない）。
    """
    goal_names = {goal.id: goal.name for goal in goals}

    def join_texts(texts: list[tuple[int, str]]) -> str:
        non_empty = [(goal_id, text) for goal_id, text in texts if text]
        if not non_empty:
            return ""
        if len(non_empty) == 1:
            return non_empty[0][1]
        return "\n\n".join(
            f"■ {goal_names.get(goal_id, '')}\n{text}" for goal_id, text in non_empty
        )

    diary_body = join_texts([(entry.goal_id, entry.diary_body) for entry in entries])
    diary_learned = join_texts([(entry.goal_id, entry.diary_learned) for entry in entries])
    return diary_body, diary_learned


def build_goal_summary(goals: list[Goal], today: dt.date) -> str:
    """{{goal_summary}}: 目標名、科目構成、各科目の受験日、残日数（17.2）。"""
    if not goals:
        return "（進行中の目標はありません）"
    lines: list[str] = []
    for goal in goals:
        lines.append(f"■ {goal.name}")
        subjects = sorted(goal.exam_subjects, key=lambda s: s.display_order)
        if not subjects:
            lines.append("  （試験科目未登録）")
            continue
        for subject in subjects:
            exam_date = material_service.effective_exam_date(subject)
            lines.append(
                f"  ・{subject.name}：受験日 {exam_date.isoformat()}"
                f"（{_format_days_remaining(today, exam_date)}）"
            )
    return "\n".join(lines)


def build_material_status_entries(
    session: Session, goals: list[Goal], today: dt.date
) -> list[MaterialStatusEntry]:
    """{{material_status}}: 目標ごとの作業項目（スケジュール行）の状況一覧。

    教材の総量・周回・日次ノルマ・速度・完了予測（旧実装）は、教材分量の廃止に伴い
    schedule_service.format_schedule_rows_for_promptと同じ形式のスケジュール行一覧に
    差し替えた（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-09、CLAUDE.md
    DRYの原則）。ScheduleItemはMaterialに紐づかない（目標単位）ため、エントリの粒度も
    教材単位から目標単位へ変更している。

    活性化後に唯一の試験科目が削除されるとexam_subjectsが空になりうる（削除時のガード
    なし、DELETE /subjects/{id}は目標が編集可能かのみ確認する）ため、その場合は
    goal.start_dateを暫定の期限とする（roadmap_service._exam_roadmapと同じ防御、
    CLAUDE.md DRYの原則）。
    """
    description_max_chars = setting_reader.get_int(
        session, SCHEDULE_REVISION_DESCRIPTION_MAX_CHARS_IN_PROMPT
    )
    entries: list[MaterialStatusEntry] = []
    for goal in goals:
        items = schedule_service.list_items_for_goal(session, goal.id)
        rows_text = schedule_service.format_schedule_rows_for_prompt(
            items, today, description_max_chars
        )
        due_date = (
            material_service.compute_due_date(goal.exam_subjects, goal.start_date)
            if goal.exam_subjects
            else goal.start_date
        )
        entries.append(MaterialStatusEntry(due_date=due_date, text=f"■ {goal.name}\n{rows_text}"))
    return entries


def build_buffer_usage_rate_text(
    session: Session, goals: list[Goal], today: dt.date, treat_holiday_as_buffer: bool
) -> str:
    """{{buffer_usage_rate}}: バッファ日の消費状況（17.2、13.1）。"""
    if not goals:
        return "（進行中の目標はありません）"
    lines = []
    for goal in goals:
        rate = metrics_service.compute_buffer_usage_rate(
            session, goal, today, treat_holiday_as_buffer
        )
        rate_text = f"{rate:.0%}" if rate is not None else "算出不可（経過バッファ日なし）"
        lines.append(f"{goal.name}: {rate_text}")
    return "\n".join(lines)


def build_today_logs_text(items: list[StudyLogItem], materials_by_id: dict[int, Material]) -> str:
    """{{today_logs}}: 本日の教材別実績（投下時間、品質指標、17.2）。

    完了分量・周回は廃止済み（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-04）。
    """
    if not items:
        return "（本日の実績入力はまだありません）"
    lines = []
    for item in items:
        material = materials_by_id[item.material_id]
        minutes_text = f"{item.minutes}分" if item.minutes else "時間未入力"
        quality_text = f"、品質指標 {item.quality_value}" if item.quality_value is not None else ""
        lines.append(f"・{material.name}: {minutes_text}{quality_text}")
    return "\n".join(lines)


def build_progress_summary(session: Session, goals: list[Goal], today: dt.date) -> str:
    """{{progress_summary}}: 目標ごとの進捗率（D-13・D-14と同じScheduleItem完了件数比率）。

    教材ごとの進捗率・現在周回（旧実装）は、教材分量の廃止に伴い目標単位の指標へ
    差し替えた（D-09）。
    """
    if not goals:
        return "（進行中の目標はありません）"
    lines = []
    for goal in goals:
        ratio = schedule_service.compute_goal_completion_ratio(session, goal.id)
        lines.append(f"・{goal.name}: {ratio:.0%}")
    return "\n".join(lines)


def build_recent_activity_text(
    session: Session, goals: list[Goal], today: dt.date, lookback_days: int = 7
) -> str:
    """{{recent_activity}}: 直近N日間の報告状況と実績（17.4、既定7日）。

    渡された目標群の教材に紐づくstudy_logのみを集計する（他目標の実績が混入しないよう
    study_log.material_idで絞り込む、未決事項L-04関連。「今日の一言」を目標ごとに独立
    生成する際、他目標の活動量が混ざらないようにするために必須）。
    """
    if not goals:
        return "（進行中の目標はありません）"
    material_ids = [material.id for goal in goals for material in goal.materials]
    if not material_ids:
        return "（対象教材はありません）"
    period_start = today - dt.timedelta(days=lookback_days - 1)
    rows = (
        session.query(
            DailyRecord.record_date, DailyRecord.exam_record_state, StudyLog.minutes_spent
        )
        .join(StudyLog, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id.in_(material_ids),
            DailyRecord.record_date >= period_start,
            DailyRecord.record_date <= today,
        )
        .all()
    )
    if not rows:
        return "（直近の実績はありません）"
    totals: dict[tuple[dt.date, RecordState | None], int] = defaultdict(int)
    for record_date, record_state, minutes in rows:
        totals[(record_date, record_state)] += minutes or 0
    lines = [
        f"・{record_date.isoformat()}: "
        f"{'報告済み' if record_state == RecordState.REPORTED else '進捗のみ'}、"
        f"投下時間計 {minutes}分"
        for (record_date, record_state), minutes in sorted(totals.items())
    ]
    return "\n".join(lines)


def build_recent_study_entries(
    session: Session, goal: Goal, period_start: dt.date, period_end: dt.date
) -> list[DatedLogEntry]:
    """{{recent_logs}}（DAILY_FEEDBACK、S04 G2）: 週次要約がまだ無い過去日の実績＋日記を
    1日1エントリに整形する（17.2新設）。

    build_week_logs_text・build_week_diaries_textの日次版に相当する（クエリは
    _fetch_study_log_rows・_fetch_diary_rowsへ共通化済み、CLAUDE.md DRYの原則）。
    実績・日記のいずれか一方しか無い日も、両方無い日はエントリを作らない
    （list_active_exam_goals等と同じ「記録が無ければ出力しない」方針）。
    呼び出し側（daily_feedback_service）がai_context_common.build_past_record_entriesへ
    渡すraw_entriesとして使う。record_dateの古い順（昇順）で返す。
    """
    material_ids = [material.id for material in goal.materials]
    logs_by_date: dict[dt.date, list[str]] = defaultdict(list)
    if material_ids:
        log_rows = _fetch_study_log_rows(session, material_ids, period_start, period_end)
        material_names = {material.id: material.name for material in goal.materials}
        for record_date, material_id, minutes in log_rows:
            minutes_text = f"{minutes}分" if minutes else "時間未入力"
            logs_by_date[record_date].append(f"・{material_names[material_id]}: {minutes_text}")

    diary_by_date: dict[dt.date, str] = {}
    diary_rows = _fetch_diary_rows(session, goal.id, period_start, period_end)
    for record_date, diary_body, diary_learned in diary_rows:
        # build_week_diaries_text（週次要約向け）は「行動・所感→学んだこと」の順だが、
        # ここは当日の本来のDAILY_FEEDBACKテンプレート（diary_learnedを先に配置、17.2）と
        # 揃え「学んだこと→行動・所感」の順にする（学んだことが入力欄の主役、17.2の既存
        # コメント参照）。週次要約側の順序は本改修の対象外（別件、開発Todo S04参照）。
        diary_by_date[record_date] = (
            f"学んだこと: {diary_learned or ''}\n行動・所感: {diary_body or ''}"
        )

    dates = sorted(set(logs_by_date) | set(diary_by_date))
    entries = []
    for record_date in dates:
        blocks = []
        if record_date in logs_by_date:
            blocks.append("実績:\n" + "\n".join(logs_by_date[record_date]))
        if record_date in diary_by_date:
            blocks.append(diary_by_date[record_date])
        text = f"【{record_date.isoformat()}】\n" + "\n".join(blocks)
        entries.append(DatedLogEntry(record_date=record_date, text=text))
    return entries


def build_week_logs_text(
    session: Session, goal: Goal, week_start: dt.date, week_end: dt.date
) -> str:
    """{{week_logs}}: 週内の日別実績（投下時間、17.3）。"""
    material_ids = [material.id for material in goal.materials]
    if not material_ids:
        return "（対象教材はありません）"
    rows = _fetch_study_log_rows(session, material_ids, week_start, week_end)
    if not rows:
        return "（この週の実績はありません）"
    material_names = {material.id: material.name for material in goal.materials}
    lines = []
    for record_date, material_id, minutes in rows:
        minutes_text = f"{minutes}分" if minutes else "時間未入力"
        lines.append(f"・{record_date.isoformat()} {material_names[material_id]}: {minutes_text}")
    return "\n".join(lines)


def build_week_diaries_text(
    session: Session, goal: Goal, week_start: dt.date, week_end: dt.date
) -> str:
    """{{week_diaries}}: 週内の日記（行動・所感、学んだこと、17.3）。

    日記は目標別（DailyGoalDiary）に保持しているため、goal_idで絞り込む
    （複数目標が同時進行していた週に他目標の日記が混入しないようにする、L-04関連）。
    """
    rows = _fetch_diary_rows(session, goal.id, week_start, week_end)
    if not rows:
        return "（この週の日記はありません）"
    return "\n\n".join(
        f"【{record_date.isoformat()}】\n"
        f"行動・所感: {diary_body or ''}\n"
        f"学んだこと: {diary_learned or ''}"
        for record_date, diary_body, diary_learned in rows
    )


def build_week_metrics_text(
    session: Session,
    goal: Goal,
    week_start: dt.date,
    week_end: dt.date,
    treat_holiday_as_buffer: bool,
) -> str:
    """{{week_metrics}}: 週の集計値（総投下時間、品質指標平均、報告日数、バッファ消費、17.3）。"""
    material_ids = [material.id for material in goal.materials]
    rows = (
        session.query(StudyLog.minutes_spent, StudyLog.quality_value)
        .join(DailyRecord, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id.in_(material_ids),
            DailyRecord.record_date >= week_start,
            DailyRecord.record_date <= week_end,
        )
        .all()
        if material_ids
        else []
    )
    total_minutes = sum(row.minutes_spent or 0 for row in rows)
    qualities = [row.quality_value for row in rows if row.quality_value is not None]
    avg_quality_text = f"{sum(qualities) / len(qualities):.1f}" if qualities else "データなし"

    reported_days = (
        session.query(DailyRecord.id)
        .filter(
            DailyRecord.record_date >= week_start,
            DailyRecord.record_date <= week_end,
            DailyRecord.exam_record_state == RecordState.REPORTED,
        )
        .count()
    )

    # バッファ日の消費状況は metrics_service へ共通化した13.1の算出処理を使う
    # （集計窓が週内である点だけがバッファ消費率と異なる、CLAUDE.md DRYの原則）。
    consumed_days, buffer_days = metrics_service.compute_buffer_consumption(
        session, goal, week_start, week_end, treat_holiday_as_buffer
    )
    buffer_rate_text = f"{consumed_days / buffer_days:.0%}" if buffer_days else "算出不可"

    return (
        f"総投下時間: {total_minutes / 60:.1f}時間\n"
        f"品質指標平均: {avg_quality_text}\n"
        f"報告日数: {reported_days}日\n"
        f"バッファ消費率: {buffer_rate_text}"
    )


# --- 総括レポート（GOAL_RETROSPECTIVE、17.5、実装フェーズ分割計画書Phase10） ---


def build_material_summary_text(session: Session, materials: list[Material]) -> str:
    """{{material_summary}}: 教材ごとの投下時間（17.5）。

    総量・予定周回・実績周回（旧実装）は教材分量の廃止に伴い廃止した（D-02・D-15）。
    """
    if not materials:
        return "（対象教材はありません）"
    lines = []
    for material in materials:
        total_minutes = (
            session.query(func.sum(StudyLog.minutes_spent))
            .filter(StudyLog.material_id == material.id)
            .scalar()
            or 0
        )
        lines.append(f"・{material.name}: 投下時間 {total_minutes / 60:.1f}時間")
    return "\n".join(lines)


def build_overall_metrics_text(
    session: Session, goal: Goal, today: dt.date, treat_holiday_as_buffer: bool
) -> str:
    """{{overall_metrics}}: 総投下時間、学習日数、報告率、バッファ消費率、リプラン回数（17.5）。"""
    # schedule_revision_serviceが本モジュールをトップレベルでimportしているため、
    # ここでトップレベルimportすると循環importになる（record_service_exam._apply_study_logsの
    # weekly_summary_service遅延importと同じ理由・同じ対策）。
    from app.services import schedule_revision_service

    material_ids = [material.id for material in goal.materials]
    study_summary = metrics_service.compute_study_summary(session, material_ids)
    total_minutes = study_summary.total_minutes
    study_days = study_summary.study_days
    report_rate = metrics_service.compute_report_rate(session, goal, today)
    buffer_usage_rate = metrics_service.compute_buffer_usage_rate(
        session, goal, today, treat_holiday_as_buffer
    )
    buffer_usage_text = f"{buffer_usage_rate:.0%}" if buffer_usage_rate is not None else "算出不可"
    # リプラン回数は承認済みのスケジュール修正件数（旧metrics_service.compute_replan_count
    # 〈plan_baselineの件数〉の代替、D-08）。
    replan_count = schedule_revision_service.count_approved_changes(session, goal)
    return (
        f"総投下時間: {total_minutes / 60:.1f}時間\n"
        f"学習日数: {study_days}日\n"
        f"報告率: {report_rate:.0%}\n"
        f"バッファ消費率: {buffer_usage_text}\n"
        f"リプラン回数: {replan_count}回"
    )


def build_quality_trend_text(session: Session, materials: list[Material]) -> str:
    """{{quality_trend}}: 品質指標の推移（記録日別、月次集約、17.5）。

    グルーピング単位は周回番号→記録日に変更した（D-15）。
    """
    if not materials:
        return "（対象教材はありません）"
    lines = []
    for material in materials:
        points = metrics_service.compute_quality_trend(
            session, material.id, _RETROSPECTIVE_QUALITY_GRANULARITY
        )
        if not points:
            continue
        points_text = "、".join(f"{p.period_start.isoformat()}: {p.value:.1f}" for p in points)
        lines.append(f"・{material.name}: {points_text}")
    return "\n".join(lines) if lines else "（品質指標の記録はありません）"


def build_replan_history_text(session: Session, goal: Goal) -> str:
    """{{replan_history}}: リプラン履歴（承認済みのスケジュール修正、日付・作業項目・
    予定期間の変更前後、17.5）。

    旧実装（PlanBaseline、契機・変更前後のノルマ・残量・残日数）は教材分量の廃止に伴い
    廃止した。リプランの起点がスケジュール画面＋AI修正案に一本化された（D-08・D-10）ため、
    承認済みのScheduleRevisionProposalItemを代わりに列挙する。
    """
    rows = (
        session.query(ScheduleRevisionProposalItem, ScheduleItem.title)
        .join(
            ScheduleRevisionProposal,
            ScheduleRevisionProposalItem.proposal_id == ScheduleRevisionProposal.id,
        )
        .join(ScheduleItem, ScheduleRevisionProposalItem.schedule_item_id == ScheduleItem.id)
        .filter(
            ScheduleRevisionProposal.goal_id == goal.id,
            ScheduleRevisionProposalItem.decision == ScheduleRevisionDecision.APPROVED,
        )
        .order_by(ScheduleRevisionProposalItem.decided_at)
        .all()
    )
    if not rows:
        return "（スケジュール修正の承認履歴はありません）"
    lines = []
    for change, title in rows:
        decided_date = change.decided_at.date().isoformat() if change.decided_at else "不明"
        lines.append(
            f"・{decided_date} {title}: "
            f"{change.before_planned_start_date.isoformat()}〜"
            f"{change.before_planned_end_date.isoformat()} → "
            f"{change.applied_planned_start_date.isoformat()}〜"
            f"{change.applied_planned_end_date.isoformat()}"
        )
    return "\n".join(lines)


def build_exam_results_text(session: Session, goal: Goal) -> str:
    """{{exam_results}}: 科目ごとの合否と得点（17.5）。"""
    if not goal.exam_subjects:
        return "（試験科目未登録）"
    is_english = setting_reader.is_english_locale(session)
    result_labels = _EXAM_RESULT_LABELS_EN if is_english else _EXAM_RESULT_LABELS_JA
    lines = []
    for subject in sorted(goal.exam_subjects, key=lambda s: s.display_order):
        result = subject.exam_result
        if result is None:
            lines.append(f"・{subject.name}: 未登録")
            continue
        score_text = f"、得点 {result.score}" if result.score is not None else ""
        lines.append(
            f"・{subject.name}: {result_labels[result.result]}{score_text}"
            f"（受験日 {result.taken_date.isoformat()}）"
        )
    return "\n".join(lines)
