"""振り返り（テーマ累積）のAPIスキーマ（仕様書6.1.3、データ構造編5.6）。"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field

from app.constants.enums import RecapSourceKind
from app.constants.recap import RECAP_THEME_NAME_MAX_LENGTH


class RecapThemeSummaryRead(BaseModel):
    id: int
    name: str
    entry_count: int
    updated_at: dt.datetime
    #: 復習クイズの生成済み件数（0＝未生成、開発Todo_復習クイズ_v1.0）。
    quiz_question_count: int


class RecapThemeEntryRead(BaseModel):
    source_kind: RecapSourceKind
    record_date: dt.date
    text: str


class RecapThemeDetailRead(BaseModel):
    id: int
    goal_id: int
    name: str
    body: str
    updated_at: dt.datetime
    entries: list[RecapThemeEntryRead]
    #: 復習クイズの生成済み件数（0＝未生成、開発Todo_復習クイズ_v1.0）。
    quiz_question_count: int
    #: 今日の復習は資格試験目標に限るため、読書目標ではクイズの作成UIを表示しない
    #: （仕様変更2026-12-03、`ThemeQuizGoalCategoryError`）。
    can_generate_quiz: bool


class RecapThemeRename(BaseModel):
    name: str = Field(min_length=1, max_length=RECAP_THEME_NAME_MAX_LENGTH)


class RecapThemeMerge(BaseModel):
    target_theme_id: int = Field(gt=0)
