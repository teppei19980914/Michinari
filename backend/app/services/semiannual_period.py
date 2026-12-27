"""半期（6ヶ月区分）の期間計算（開発Todo_道のりマップ_v1.0.md §0 U9、
開発Todo_節目のお祝い_v1.0 M4）。

半期評価レポート生成機能（旧work_report_service.generate_semiannual_review）の廃止後も、
「半期」という期間区分自体は道のりマップ（roadmap_service._work_roadmap）・節目のお祝い
（milestone_service_work.detect_work_milestones）が仕事目標の起点・終点、評価期間完走の
判定に使い続けるため、レポート生成ロジックから独立したこの日付計算専用モジュールへ
切り出した（2026-12-27、半期評価タブ完全廃止）。goal_retrospective・AI・prompt_templateの
いずれにも依存しない。
"""

import calendar as calendar_module
import datetime as dt


def default_semiannual_period_key(today: dt.date) -> str:
    """対象日が属する半期のperiod_key（H1=3〜8月、H2=9月〜翌2月）。"""
    if 3 <= today.month <= 8:
        return f"{today.year}-H1"
    if today.month >= 9:
        return f"{today.year}-H2"
    return f"{today.year - 1}-H2"


def previous_semiannual_period_key(period_key: str) -> str:
    """直前の半期のperiod_keyを返す（節目のお祝い機能が「直近に終了した評価期間」を
    求めるために使う）。"""
    year_text, half = period_key.split("-")
    year = int(year_text)
    return f"{year - 1}-H2" if half == "H1" else f"{year}-H1"


def semiannual_period_range(period_key: str) -> tuple[dt.date, dt.date]:
    """半期の対象期間（開始日・終了日）を返す（道のりマップ：仕事目標の道の起点・終点として
    roadmap_service・dashboard.pyから参照する）。"""
    year_text, half = period_key.split("-")
    year = int(year_text)
    if half == "H1":
        return dt.date(year, 3, 1), dt.date(year, 8, 31)
    next_year = year + 1
    last_day = 29 if calendar_module.isleap(next_year) else 28
    return dt.date(year, 9, 1), dt.date(next_year, 2, last_day)
