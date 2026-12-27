"""semiannual_period のテスト（開発Todo_道のりマップ_v1.0.md §0 U9、
開発Todo_節目のお祝い_v1.0 M4）。

半期という期間計算は、半期評価レポート生成機能の廃止後も道のりマップ
（roadmap_service）・節目のお祝い（milestone_service_work）が依存するため
独立モジュールとして存続する（work_report_serviceからの分離）。
"""

import datetime as dt

import pytest

from app.services import semiannual_period


@pytest.mark.parametrize(
    "today, expected",
    [
        (dt.date(2026, 3, 1), "2026-H1"),
        (dt.date(2026, 8, 31), "2026-H1"),
        (dt.date(2026, 9, 1), "2026-H2"),
        (dt.date(2026, 12, 31), "2026-H2"),
        (dt.date(2027, 1, 1), "2026-H2"),
        (dt.date(2027, 2, 28), "2026-H2"),
    ],
)
def test_default_semiannual_period_key(today, expected):
    assert semiannual_period.default_semiannual_period_key(today) == expected


def test_previous_semiannual_period_key():
    assert semiannual_period.previous_semiannual_period_key("2026-H1") == "2025-H2"
    assert semiannual_period.previous_semiannual_period_key("2026-H2") == "2026-H1"


def test_semiannual_period_range_h1():
    date_from, date_to = semiannual_period.semiannual_period_range("2026-H1")
    assert date_from == dt.date(2026, 3, 1)
    assert date_to == dt.date(2026, 8, 31)


def test_semiannual_period_range_h2_leap_year():
    """H2は翌年2月末日まで。2028年は閏年のため2月29日までとなる。"""
    date_from, date_to = semiannual_period.semiannual_period_range("2027-H2")
    assert date_from == dt.date(2027, 9, 1)
    assert date_to == dt.date(2028, 2, 29)


def test_semiannual_period_range_h2_non_leap_year():
    date_from, date_to = semiannual_period.semiannual_period_range("2026-H2")
    assert date_from == dt.date(2026, 9, 1)
    assert date_to == dt.date(2027, 2, 28)
