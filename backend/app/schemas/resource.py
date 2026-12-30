"""曜日別の日種別既定値・1日の境界時刻・祝日の扱いのスキーマ（データ構造編5.2・6.2、
仕様書6.3）。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class DayBoundaryHourRead(BaseModel):
    day_boundary_hour: int


class DayBoundaryHourUpdate(BaseModel):
    day_boundary_hour: int = Field(ge=0, le=11)


class HolidayTreatAsBufferRead(BaseModel):
    treat_as_buffer: bool


class HolidayTreatAsBufferUpdate(BaseModel):
    treat_as_buffer: bool
