"""分析画面のレスポンススキーマ（仕様書6.8 SC-09、実装フェーズ分割計画書Phase9）。

ここで返す値はいずれもDBに保存しない派生値であり、metrics_service/analytics_serviceを
組み合わせて都度算出する（CLAUDE.md「日次ノルマ・残量・現在周回の保存」禁止と同じ原則）。
教材の進捗・完了予測・実効速度・ガントチャート（旧ANL-04〜06）は教材分量の廃止
（教材分量廃止・スケジュール統合 D-06・D-07）に伴い撤去した。計画の可視化は
スケジュール機能（`ScheduleGanttPanel`）に一本化する。
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel

from app.constants.enums import Granularity


class QualityTrendPointRead(BaseModel):
    """品質推移グラフの1点（14.2の集約規則で平均化済み）。"""

    period_start: dt.date
    value: float
    sample_count: int


class MaterialQualityTrendRead(BaseModel):
    """教材の品質指標の推移（D-15、グルーピング単位は周回番号→記録日に変更）。"""

    material_id: int
    material_name: str
    passing_score: float | None
    points: list[QualityTrendPointRead]


class QualityAnalyticsRead(BaseModel):
    """GET /analytics/quality（仕様書6.8「品質推移」タブ、ANL-01〜03）。"""

    granularity: Granularity
    materials: list[MaterialQualityTrendRead]


class GrowthDescriptionEntryRead(BaseModel):
    """GET /analytics/growth-descriptions（仕様書6.8「成長記述」タブ、ANL-07）。

    データ構造編8章のエンドポイント一覧に明記のないPhase9実装判断による追加。
    根拠はanalytics_service.list_growth_descriptionsのdocstringを参照。

    message_id・goal_id はPhase26で追加。goal_id が null のエントリは目標単位分離より
    前のレガシーメッセージ（未割り当て）であり、PATCH /analytics/growth-descriptions/{id}
    で利用者が目標を割り当てられる。
    """

    message_id: int
    record_date: dt.date
    content: str
    goal_id: int | None


class GrowthDescriptionAssignRequest(BaseModel):
    """PATCH /analytics/growth-descriptions/{message_id}（成長記述への目標の手動割り当て、
    Phase26）。"""

    goal_id: int


class ReadingLogEntryRead(BaseModel):
    """GET /analytics/reading-logs（仕様書6.8「読書記録」タブ、読書目標category=READING向け）。"""

    record_date: dt.date
    recall_body: str
    current_page: int | None


class WorkLogEntryRead(BaseModel):
    """GET /analytics/work-logs（仕様書6.8「業務記録」タブ、仕事目標category=WORK向け）。"""

    record_date: dt.date
    body: str


class MoodTrendPointRead(BaseModel):
    """GET /analytics/mood（ひとこと記録モード「気分の推移」タブ、開発Todo
    「ひとこと記録」v1.0 要件5）。
    """

    record_date: dt.date
    mood_value: int


class QuizAccuracyPointRead(BaseModel):
    period_start: dt.date
    period_end: dt.date
    answer_count: int
    correct_count: int


class QuizThemeAccuracyRead(BaseModel):
    theme_id: int
    theme_name: str
    answer_count: int
    correct_count: int


class QuizAccuracyAnalyticsRead(BaseModel):
    """GET /analytics/quiz-accuracy（仕様書6.8「クイズ正答率」タブ、資格試験・読書向け）。"""

    trend: list[QuizAccuracyPointRead]
    weak_themes: list[QuizThemeAccuracyRead]
