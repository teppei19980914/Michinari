"""分析のAPI（仕様書6.8 SC-09、データ構造編8章、実装フェーズ分割計画書Phase9）。

metrics_service・analytics_service・material_serviceを呼び出して組み立てるだけの薄い層
（データ構造編8.1「api層: 業務ロジックの記述」禁止、dashboard.pyと同じ方針）。

仕様書6.8の成長記述タブ（ANL-07、MVP）に対応するエンドポイントが、データ構造編8章の
エンドポイント一覧から漏れているため、/analytics/growth-descriptions を追加した
（Phase9実装判断、根拠はanalytics_service.list_growth_descriptionsのdocstring参照）。

教材の進捗（旧/progress）・完了予測（旧/forecast）・実効速度（旧/speed）・ガントチャート
（旧/gantt、ANL-04）は、教材分量の廃止（教材分量廃止・スケジュール統合 D-06・D-07）に伴い
撤去した。計画の可視化・リプランはスケジュール機能（`ScheduleGanttPanel`・
schedule_revision_service）に一本化する。品質推移（/quality）のみ、品質指標がMaterialの
設定として存続する（D-02・D-15）ため維持し、グルーピング単位を周回番号から記録日に変更した。

読書（READING）・仕事（WORK）目標向けには /analytics/reading-logs・/analytics/work-logs を
新設し、Material非依存の日次記録一覧（想起記録・業務記録）を返す（Phase25判断）。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants.app_setting_keys import DISPLAY_DEFAULT_GRANULARITY
from app.constants.enums import Granularity
from app.database import get_db
from app.models.goal import Goal
from app.models.material import Material
from app.schemas.analytics import (
    GrowthDescriptionAssignRequest,
    GrowthDescriptionEntryRead,
    MaterialQualityTrendRead,
    MoodTrendPointRead,
    QualityAnalyticsRead,
    QualityTrendPointRead,
    QuizAccuracyAnalyticsRead,
    QuizAccuracyPointRead,
    QuizThemeAccuracyRead,
    ReadingLogEntryRead,
    WorkLogEntryRead,
)
from app.services import (
    analytics_service,
    goal_service,
    material_service,
    metrics_service,
    setting_reader,
)

router = APIRouter(tags=["analytics"])


def _get_goal_and_active_materials(session: Session, goal_id: int) -> tuple[Goal, list[Material]]:
    goal = goal_service.get_goal(session, goal_id)
    return goal, material_service.list_active_materials(goal)


@router.get("/analytics/quality", response_model=QualityAnalyticsRead)
def get_quality_analytics(
    goal_id: int,
    granularity: Granularity | None = None,
    session: Session = Depends(get_db),
) -> QualityAnalyticsRead:
    _, materials = _get_goal_and_active_materials(session, goal_id)
    resolved_granularity = granularity or Granularity(
        setting_reader.get_str(session, DISPLAY_DEFAULT_GRANULARITY)
    )

    materials_out = []
    for material in materials:
        points = metrics_service.compute_quality_trend(session, material.id, resolved_granularity)
        materials_out.append(
            MaterialQualityTrendRead(
                material_id=material.id,
                material_name=material.name,
                passing_score=metrics_service.resolve_passing_score(material),
                points=[
                    QualityTrendPointRead(
                        period_start=p.period_start,
                        value=p.value,
                        sample_count=p.sample_count,
                    )
                    for p in points
                ],
            )
        )
    return QualityAnalyticsRead(granularity=resolved_granularity, materials=materials_out)


@router.get("/analytics/growth-descriptions", response_model=list[GrowthDescriptionEntryRead])
def get_growth_descriptions(
    goal_id: int, session: Session = Depends(get_db)
) -> list[GrowthDescriptionEntryRead]:
    """成長記述タブ（仕様書6.8、ANL-07）。Phase26で目標単位に分離した。goal_idで指定した
    目標宛てのメッセージに加え、同カテゴリの未割り当て（移行前のレガシー、goal_id=NULL）の
    メッセージも合わせて返す（analytics_service.list_growth_descriptionsのdocstring参照）。
    """
    goal = goal_service.get_goal(session, goal_id)
    entries = analytics_service.list_growth_descriptions(session, goal)
    return [
        GrowthDescriptionEntryRead(
            message_id=e.message_id, record_date=e.record_date, content=e.content, goal_id=e.goal_id
        )
        for e in entries
    ]


@router.patch(
    "/analytics/growth-descriptions/{message_id}", response_model=GrowthDescriptionEntryRead
)
def assign_growth_description_goal(
    message_id: int,
    payload: GrowthDescriptionAssignRequest,
    session: Session = Depends(get_db),
) -> GrowthDescriptionEntryRead:
    """未割り当ての成長記述（goal_id=NULL）に目標を手動で割り当てる（Phase26補足）。
    analytics_service.assign_growth_description_goalのdocstring参照。
    """
    message = analytics_service.get_chat_message(session, message_id)
    goal = goal_service.get_goal(session, payload.goal_id)
    analytics_service.assign_growth_description_goal(session, message, goal)
    session.commit()
    return GrowthDescriptionEntryRead(
        message_id=message.id,
        record_date=message.daily_record.record_date,
        content=message.content,
        goal_id=message.goal_id,
    )


@router.get("/analytics/reading-logs", response_model=list[ReadingLogEntryRead])
def get_reading_log_analytics(
    goal_id: int, session: Session = Depends(get_db)
) -> list[ReadingLogEntryRead]:
    """読書目標（category=READING）向けの分析タブ「読書記録」（仕様書6.8補足）。

    資格試験の品質推移等5タブはMaterial（教材）に依存するため読書目標には適用できず、
    代わりに日々の想起記録を新しい順に列挙する（analytics_service.list_reading_log_entries
    のdocstring参照）。書籍未登録の場合は空配列を返す（エラーとしない）。
    """
    goal = goal_service.get_goal(session, goal_id)
    if goal.book is None:
        return []
    entries = analytics_service.list_reading_log_entries(session, goal.book)
    return [
        ReadingLogEntryRead(
            record_date=e.record_date,
            recall_body=e.recall_body,
            current_page=e.current_page,
        )
        for e in entries
    ]


@router.get("/analytics/work-logs", response_model=list[WorkLogEntryRead])
def get_work_log_analytics(
    goal_id: int, session: Session = Depends(get_db)
) -> list[WorkLogEntryRead]:
    """仕事目標（category=WORK）向けの分析タブ「業務記録」（仕様書6.8補足）。

    読書と同じ理由でMaterial非依存の一覧表示とする（analytics_service.list_work_log_entries
    のdocstring参照）。案件情報未登録の場合は空配列を返す（エラーとしない）。
    """
    goal = goal_service.get_goal(session, goal_id)
    if goal.work_assignment is None:
        return []
    entries = analytics_service.list_work_log_entries(session, goal.work_assignment)
    return [WorkLogEntryRead(record_date=e.record_date, body=e.body) for e in entries]


@router.get("/analytics/mood", response_model=list[MoodTrendPointRead])
def get_mood_analytics(
    goal_id: int, session: Session = Depends(get_db)
) -> list[MoodTrendPointRead]:
    """分析画面「気分の推移」タブ（ひとこと記録モード、開発Todo「ひとこと記録」v1.0 要件5）。

    気分は目標ではなくカテゴリ（EXAM/READING/WORK）に紐づく（daily_record_mood）ため、
    goal_idから目標のカテゴリを解決し、そのカテゴリの気分推移を古い順に返す（同じカテゴリの
    複数目標で同じ推移が表示される。他の分析タブと同じくgoal_idで呼ぶ既存の呼び出し規約に
    合わせるための設計、開発Todo §1.1）。気分を1件も入力していない場合は空配列を返す。
    """
    goal = goal_service.get_goal(session, goal_id)
    entries = analytics_service.list_mood_trend_entries(session, goal.category)
    return [MoodTrendPointRead(record_date=e.record_date, mood_value=e.mood_value) for e in entries]


@router.get("/analytics/quiz-accuracy", response_model=QuizAccuracyAnalyticsRead)
def get_quiz_accuracy_analytics(
    goal_id: int, session: Session = Depends(get_db)
) -> QuizAccuracyAnalyticsRead:
    """資格試験・読書目標向けの分析タブ「クイズ正答率」（開発Todo_復習クイズ_v1.0、仕様書6.8）。

    解答履歴が1件も無い場合は空（trend・weak_themesとも空配列）を返す（エラーとしない）。
    """
    goal = goal_service.get_goal(session, goal_id)
    trend = analytics_service.compute_quiz_accuracy_trend(session, goal)
    weak_themes = analytics_service.compute_quiz_theme_accuracy(session, goal)
    return QuizAccuracyAnalyticsRead(
        trend=[
            QuizAccuracyPointRead(
                period_start=p.period_start,
                period_end=p.period_end,
                answer_count=p.answer_count,
                correct_count=p.correct_count,
            )
            for p in trend
        ],
        weak_themes=[
            QuizThemeAccuracyRead(
                theme_id=t.theme_id,
                theme_name=t.theme_name,
                answer_count=t.answer_count,
                correct_count=t.correct_count,
            )
            for t in weak_themes
        ],
    )
