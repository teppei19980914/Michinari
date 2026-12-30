"""曜日別の日種別既定値・1日の境界時刻・祝日の扱いのCRUD（設計書データ構造編5.2・6.2、
仕様書6.3・10章）。いずれも論理日・カレンダー（calendar_service）の基盤設定であり、
リソース配分（時間スロット）とは独立した概念のため、スロット撤廃（2026-12、読書目標の
リソース配分・スロット廃止）後もそのまま残す。
"""

from sqlalchemy.orm import Session

from app.constants.app_setting_keys import CALENDAR_DAY_BOUNDARY_HOUR, HOLIDAY_TREAT_AS_BUFFER
from app.constants.enums import DayType
from app.models.setting import AppSetting, DayTypeDefault
from app.services import setting_reader
from app.services.exceptions import AppSettingNotFoundError, ValidationError

_VALID_WEEKDAYS = frozenset(range(7))
#: 曜日既定値に設定できない日種別（models/setting.py: 「OFFは既定値に設定できない」）。
_FORBIDDEN_DEFAULT_DAY_TYPE = DayType.OFF
#: 1日の境界時刻の許容範囲（仕様書10章「0時から11時の範囲とする」）。
_MIN_DAY_BOUNDARY_HOUR = 0
_MAX_DAY_BOUNDARY_HOUR = 11


def get_day_type_defaults(session: Session) -> dict[int, DayType]:
    return {row.weekday: row.day_type for row in session.query(DayTypeDefault).all()}


def update_day_type_defaults(session: Session, values: dict[int, DayType]) -> dict[int, DayType]:
    """曜日別の日種別既定値を一括更新する（仕様書6.3「曜日別の既定設定」）。OFFは指定不可。"""
    for weekday, day_type in values.items():
        if weekday not in _VALID_WEEKDAYS:
            raise ValidationError("Weekday must be between 0 (Mon) and 6 (Sun)")
        if day_type == _FORBIDDEN_DEFAULT_DAY_TYPE:
            raise ValidationError("OFF cannot be set as a per-weekday default")

    for weekday, day_type in values.items():
        row = session.get(DayTypeDefault, weekday)
        if row is None:
            session.add(DayTypeDefault(weekday=weekday, day_type=day_type))
        else:
            row.day_type = day_type
    session.flush()
    return get_day_type_defaults(session)


def get_day_boundary_hour(session: Session) -> int:
    """1日の境界時刻を取得する（仕様書6.3「日付が切り替わる時刻」）。"""
    return setting_reader.get_int(session, CALENDAR_DAY_BOUNDARY_HOUR)


def update_day_boundary_hour(session: Session, hour: int) -> int:
    """1日の境界時刻を更新する（仕様書10章「0時から11時の範囲とする」）。

    calendar_service.resolve_logical_today（Phase2）が読む app_setting を更新するだけであり、
    論理日の算出ロジック自体はここでは変更しない。
    """
    if not (_MIN_DAY_BOUNDARY_HOUR <= hour <= _MAX_DAY_BOUNDARY_HOUR):
        raise ValidationError("Day boundary hour must be between 0 and 11")
    row = session.get(AppSetting, CALENDAR_DAY_BOUNDARY_HOUR)
    if row is None:
        raise AppSettingNotFoundError(CALENDAR_DAY_BOUNDARY_HOUR)
    row.value = str(hour)
    session.flush()
    return hour


def get_holiday_treat_as_buffer(session: Session) -> bool:
    """祝日を一律でバッファ日として扱うかを取得する（仕様書6.3「日種別の既定設定」）。"""
    return setting_reader.get_bool(session, HOLIDAY_TREAT_AS_BUFFER)


def update_holiday_treat_as_buffer(session: Session, treat_as_buffer: bool) -> bool:
    row = session.get(AppSetting, HOLIDAY_TREAT_AS_BUFFER)
    if row is None:
        raise AppSettingNotFoundError(HOLIDAY_TREAT_AS_BUFFER)
    row.value = "true" if treat_as_buffer else "false"
    session.flush()
    return treat_as_buffer
