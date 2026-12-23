"""教材のリクエスト/レスポンススキーマ（データ構造編5.3、仕様書6.2）。

分量・周回数は廃止済み（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-02）。
進捗・ノルマはスケジュール機能（ScheduleItem）側で扱う。
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field

from app.constants.enums import Environment, QualityMetricType


class MaterialCreate(BaseModel):
    name: str = Field(min_length=1)
    subject_ids: list[int] = Field(min_length=1)
    start_date: dt.date
    due_date: dt.date | None = None
    due_date_is_manual: bool = False
    required_block_minutes: int | None = Field(default=None, ge=1)
    required_environment: Environment = Environment.ANY
    quality_metric_type: QualityMetricType = QualityMetricType.NONE


class MaterialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    subject_ids: list[int] | None = Field(default=None, min_length=1)
    start_date: dt.date | None = None
    due_date: dt.date | None = None
    due_date_is_manual: bool | None = None
    required_block_minutes: int | None = Field(default=None, ge=1)
    required_environment: Environment | None = None
    quality_metric_type: QualityMetricType | None = None


class MaterialRead(BaseModel):
    id: int
    goal_id: int
    name: str
    subject_ids: list[int]
    start_date: dt.date
    due_date: dt.date
    due_date_is_manual: bool
    required_block_minutes: int | None
    required_environment: Environment
    quality_metric_type: QualityMetricType
    is_active: bool
    display_order: int
