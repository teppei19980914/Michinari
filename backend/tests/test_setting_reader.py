"""setting_reader のテスト（型付き読み出しとキー不在時の例外）。"""

import pytest

from app.constants.app_setting_keys import (
    CALENDAR_DAY_BOUNDARY_HOUR,
    DASHBOARD_LAYOUT_CARDS,
    HOLIDAY_TREAT_AS_BUFFER,
    MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS,
    RECAP_MIN_RETENTION_RATIO,
    SERVER_GRACEFUL_SHUTDOWN_SECONDS,
)
from app.models.setting import AppSetting
from app.services import setting_reader
from app.services.exceptions import AppSettingNotFoundError


def test_get_str_returns_raw_value(seeded_session):
    assert setting_reader.get_str(seeded_session, "display.locale") == "ja"


def test_get_int_converts_value(seeded_session):
    assert setting_reader.get_int(seeded_session, SERVER_GRACEFUL_SHUTDOWN_SECONDS) == 10
    assert setting_reader.get_int(seeded_session, CALENDAR_DAY_BOUNDARY_HOUR) == 0


def test_get_float_converts_value(seeded_session):
    assert setting_reader.get_float(seeded_session, RECAP_MIN_RETENTION_RATIO) == 0.8


def test_get_bool_returns_true_for_true_value(seeded_session):
    assert setting_reader.get_bool(seeded_session, HOLIDAY_TREAT_AS_BUFFER) is True


def test_get_bool_returns_false_for_non_true_value(seeded_session):
    row = seeded_session.get(AppSetting, HOLIDAY_TREAT_AS_BUFFER)
    row.value = "false"
    seeded_session.flush()

    assert setting_reader.get_bool(seeded_session, HOLIDAY_TREAT_AS_BUFFER) is False


def test_get_raises_when_key_missing(db_session):
    """境界値: 未投入のキーを参照した場合にドメイン例外が発生すること。"""
    with pytest.raises(AppSettingNotFoundError) as excinfo:
        setting_reader.get_str(db_session, "does.not.exist")

    assert excinfo.value.key == "does.not.exist"


def test_is_english_locale_returns_false_for_japanese_default(seeded_session):
    assert setting_reader.is_english_locale(seeded_session) is False


def test_is_english_locale_returns_true_when_set_to_english(seeded_session):
    row = seeded_session.get(AppSetting, "display.locale")
    row.value = "en"
    seeded_session.flush()

    assert setting_reader.is_english_locale(seeded_session) is True


def test_get_int_list_parses_sorted_unique_values(seeded_session):
    row = seeded_session.get(AppSetting, MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS)
    row.value = "7,3,3,14"
    seeded_session.flush()

    assert setting_reader.get_int_list(seeded_session, MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS) == [
        3,
        7,
        14,
    ]


def test_get_int_list_ignores_empty_parts(seeded_session):
    row = seeded_session.get(AppSetting, MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS)
    row.value = "3,,7"
    seeded_session.flush()

    assert setting_reader.get_int_list(seeded_session, MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS) == [
        3,
        7,
    ]


def test_get_json_parses_the_seeded_default_layout(seeded_session):
    """ダッシュボードのカスタマイズ機能（1.1改XX）の既定値がJSONとして読めること。"""
    cards = setting_reader.get_json(seeded_session, DASHBOARD_LAYOUT_CARDS)

    assert cards[0] == {"id": "todayMessage", "span": 3, "hidden": False}
    assert len(cards) == 8


def test_get_json_reflects_updated_value(seeded_session):
    row = seeded_session.get(AppSetting, DASHBOARD_LAYOUT_CARDS)
    row.value = '[{"id": "stats", "span": 2, "hidden": true}]'
    seeded_session.flush()

    assert setting_reader.get_json(seeded_session, DASHBOARD_LAYOUT_CARDS) == [
        {"id": "stats", "span": 2, "hidden": True}
    ]
