"""Web公開機能・ローカル側APIのリクエスト/レスポンススキーマ（開発Todo_Web公開_v1.0 単位4）。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.constants.enums import PublishTargetType, PublishUnpublishReason


class PublishAccountCreateRequest(BaseModel):
    server_url: str
    username: str
    password: str


class PublishLoginRequest(BaseModel):
    server_url: str
    username: str
    password: str


class PublishTargetSelection(BaseModel):
    target_type: PublishTargetType
    local_id: int


class PublishTargetsPublishRequest(BaseModel):
    selections: list[PublishTargetSelection]


class PublishTargetRead(BaseModel):
    target_type: PublishTargetType
    local_id: int
    goal_id: int
    label: str
    is_work_goal: bool
    is_published: bool
    is_stale: bool
    last_published_at: datetime | None
    last_sync_error: bool = False


class PublishHistoryRead(BaseModel):
    target_type: PublishTargetType
    local_id: int
    goal_name: str
    target_label: str
    reason: PublishUnpublishReason
    changed_at: datetime


class PublishGoalHasTargetsRead(BaseModel):
    has_published_targets: bool


class PublishImportAnswersResult(BaseModel):
    """Web回答履歴のローカル取込（単位5）の結果。"""

    imported_count: int
    skipped_count: int
