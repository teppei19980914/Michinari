"""実効速度の周回別算出、必要速度、完了予測日（設計書 ロジック・プロンプト編 8〜10章）。"""

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy.orm import Session

from app.constants.domain import (
    FORECAST_ITERATION_CAP_DAYS,
    MIN_SPEED_SAMPLE_COUNT,
    REQUIRED_SPEED_LOOKBACK_DAYS,
)
from app.constants.enums import DayType
from app.models.goal import Goal
from app.models.material import Material
from app.models.record import DailyRecord, StudyLog
from app.models.setting import CalendarDayOverride
from app.services import calendar_service, cycle_service


@dataclass(frozen=True)
class CycleSpeed:
    """周回別の実効速度算出結果（8.1）。"""

    sample_count: int
    speed: float  # 分量／時間


@dataclass(frozen=True)
class EffectiveSpeed:
    """完了予測に用いる実効速度（8.2）。"""

    speed: float
    cycle_used: int
    sample_count: int


class ForecastUnavailableReason(StrEnum):
    """完了予測日が算出できない理由（8.5、10.1）。"""

    NO_SPEED_DATA = "NO_SPEED_DATA"
    ITERATION_LIMIT_EXCEEDED = "ITERATION_LIMIT_EXCEEDED"


@dataclass(frozen=True)
class ForecastResult:
    """完了予測日の算出結果（10章）。"""

    forecast_date: dt.date | None
    overrun_days: int | None
    unavailable_reason: ForecastUnavailableReason | None


def _off_dates(session: Session, dates: set[dt.date]) -> set[dt.date]:
    """指定した日付集合のうちOFF日を返す（4.1、OFFはcalendar_day_overrideでのみ設定可能）。

    compute_cycle_speeds と compute_speed_trend の双方が使う判定ロジックを共通化したもの
    （CLAUDE.md DRYの原則）。呼び出し側がいずれも rows が空でないことを確認してから
    呼ぶため（実績が0件ならOFF日判定自体が不要なため早期return済み）、dates は常に
    非空である前提でよい。
    """
    return {
        row.target_date
        for row in session.query(CalendarDayOverride).filter(
            CalendarDayOverride.target_date.in_(dates),
            CalendarDayOverride.day_type == DayType.OFF,
        )
    }


def compute_cycle_speed(session: Session, material_id: int, cycle_number: int) -> CycleSpeed | None:
    """周回 c の実効速度 speed(m, c) を算出する（8.1、8.4）。

    minutes_spent が NULL/0 の実績、および OFF日の実績は除外する。
    複数周回をまとめて扱う場合は compute_cycle_speeds を使う（N+1回避、Phase3実装）。
    """
    return compute_cycle_speeds(session, material_id, [cycle_number]).get(cycle_number)


def compute_cycle_speeds(
    session: Session, material_id: int, cycle_numbers: list[int]
) -> dict[int, CycleSpeed]:
    """複数周回の実効速度をまとめて算出する（8.1、8.4）。

    minutes_spent が NULL/0 の実績、および OFF日の実績は除外する。
    OFF は calendar_day_override でのみ設定可能なため（4.1）、override テーブルのみ参照すればよい。
    周回ごとに個別クエリを発行するとN+1になるため、対象教材の実績を一括取得してから
    周回別に集計する。
    """
    rows = (
        session.query(
            StudyLog.cycle_number,
            StudyLog.amount_completed,
            StudyLog.minutes_spent,
            DailyRecord.record_date,
        )
        .join(DailyRecord, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id == material_id,
            StudyLog.cycle_number.in_(cycle_numbers),
            StudyLog.minutes_spent.isnot(None),
            StudyLog.minutes_spent > 0,
        )
        .all()
    )
    if not rows:
        return {}

    off_dates = _off_dates(session, {row.record_date for row in rows})

    grouped: dict[int, list[tuple[float, int]]] = defaultdict(list)
    for cycle_number, amount, minutes, record_date in rows:
        if record_date not in off_dates:
            grouped[cycle_number].append((amount, minutes))

    result: dict[int, CycleSpeed] = {}
    for cycle_number, entries in grouped.items():
        total_amount = sum(amount for amount, _ in entries)
        # entries の各行は minutes_spent > 0 のクエリ条件を満たす行の部分集合のため、
        # total_hours は必ず正になる（0除算のガードは不要）。
        total_hours = sum(minutes for _, minutes in entries) / 60
        result[cycle_number] = CycleSpeed(
            sample_count=len(entries), speed=total_amount / total_hours
        )
    return result


@dataclass(frozen=True)
class SpeedTrendPoint:
    """実効速度推移グラフの1点（分析画面ANL-06、8.1を実績1件ごとに適用したもの）。"""

    record_date: dt.date
    speed: float


def compute_speed_trend(session: Session, material_id: int) -> dict[int, list[SpeedTrendPoint]]:
    """周回別の実効速度推移を算出する（8.1、分析画面ANL-06「単位時間あたり完了分量の推移を
    周回別に表示」）。

    compute_cycle_speeds は周回全体を集計した1点（sample_count・speed）を返すが、
    本関数は推移グラフ用に実績1件＝1点として日付付きで返す。除外条件（minutes_spentが
    NULL/0の実績、OFF日の実績）は compute_cycle_speeds と同じ（8.4）。
    """
    rows = (
        session.query(
            StudyLog.cycle_number,
            StudyLog.amount_completed,
            StudyLog.minutes_spent,
            DailyRecord.record_date,
        )
        .join(DailyRecord, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id == material_id,
            StudyLog.minutes_spent.isnot(None),
            StudyLog.minutes_spent > 0,
        )
        .all()
    )
    if not rows:
        return {}

    off_dates = _off_dates(session, {row.record_date for row in rows})

    grouped: dict[int, list[SpeedTrendPoint]] = defaultdict(list)
    for cycle_number, amount, minutes, record_date in rows:
        if record_date in off_dates:
            continue
        grouped[cycle_number].append(
            SpeedTrendPoint(record_date=record_date, speed=amount / (minutes / 60))
        )
    for series in grouped.values():
        series.sort(key=lambda p: p.record_date)
    return dict(grouped)


def compute_effective_speed(
    session: Session, material: Material, current_cycle: int
) -> EffectiveSpeed | None:
    """完了予測に用いる実効速度 speed_eff(m) を算出する（8.2）。

    現在周回のサンプルが3件未満のとき、直近周回（現在周回-1）の値で代替する。
    """
    current = compute_cycle_speed(session, material.id, current_cycle)
    if current is not None and current.sample_count >= MIN_SPEED_SAMPLE_COUNT:
        return EffectiveSpeed(
            speed=current.speed, cycle_used=current_cycle, sample_count=current.sample_count
        )

    if current_cycle > 1:
        previous = compute_cycle_speed(session, material.id, current_cycle - 1)
        if previous is not None:
            return EffectiveSpeed(
                speed=previous.speed,
                cycle_used=current_cycle - 1,
                sample_count=previous.sample_count,
            )

    return None


def _compute_recent_daily_hours(
    session: Session, material_id: int, today: dt.date, lookback_days: int
) -> float:
    """直近lookback_days日間（todayを含まない）の実績から、1日あたりの平均投下時間（時間）を
    算出する（9.3簡略版、2026-12のスロット配分撤廃に伴う変更）。

    分母はカレンダー日数（学習しなかった日も0として含む）とし、実際の生活ペースを
    反映した「1日あたりの平均」を見積もる。OFF日は compute_cycle_speeds と同じ考え方で
    分子・分母の両方から除外する。実績が1件も無い場合は0を返す（呼び出し側が
    「算出不能」として扱う）。
    """
    period_start = today - dt.timedelta(days=lookback_days)
    rows = (
        session.query(StudyLog.minutes_spent, DailyRecord.record_date)
        .join(DailyRecord, StudyLog.daily_record_id == DailyRecord.id)
        .filter(
            StudyLog.material_id == material_id,
            StudyLog.minutes_spent.isnot(None),
            StudyLog.minutes_spent > 0,
            DailyRecord.record_date >= period_start,
            DailyRecord.record_date < today,
        )
        .all()
    )
    if not rows:
        return 0.0

    off_dates = _off_dates(session, {row.record_date for row in rows})
    total_minutes = sum(minutes for minutes, record_date in rows if record_date not in off_dates)
    calendar_days = (today - period_start).days - len(off_dates)
    if calendar_days <= 0:
        return 0.0
    return (total_minutes / 60) / calendar_days


def compute_required_speed(
    session: Session,
    goal: Goal,
    material: Material,
    today: dt.date,
    treat_holiday_as_buffer: bool,
) -> float | None:
    """必要速度 required_speed(m) を算出する（9.3簡略版）。

    スロット配分ではなく、直近の実績から見積もった「1日あたりの平均投下時間」
    （_compute_recent_daily_hours）に基づいて残り期間の利用可能時間を見積もる
    （2026-12、EXAM目標のスロット配分撤廃に伴う変更）。available_hours(m) が0または
    直近の実績が無い場合は算出不能（None）。
    """
    day_types = calendar_service.resolve_day_types(
        session, today, material.due_date, treat_holiday_as_buffer
    )
    if not day_types:
        return None
    daily_hours = _compute_recent_daily_hours(
        session, material.id, today, REQUIRED_SPEED_LOOKBACK_DAYS
    )
    if daily_hours <= 0:
        return None
    coefficients = calendar_service.resolve_load_coefficients(
        session, goal.id, today, material.due_date
    )
    available_hours = sum(
        daily_hours * coefficients[d]
        for d, day_type in day_types.items()
        if day_type == DayType.PLAN
    )
    if available_hours <= 0:
        return None

    progress = cycle_service.get_material_progress(session, material)
    return progress.remaining / available_hours


def compute_forecast_date(
    session: Session,
    goal: Goal,
    material: Material,
    today: dt.date,
    treat_holiday_as_buffer: bool,
) -> ForecastResult:
    """完了予測日と乖離日数を算出する（10章簡略版）。バッファ日は累積対象から除外する
    （10.2）。直近の実績から見積もった「1日あたりの平均投下時間」を残日数ぶん積み上げて
    残量に達する日を求める（2026-12、EXAM目標のスロット配分撤廃に伴う変更）。
    """
    progress = cycle_service.get_material_progress(session, material)
    effective_speed = compute_effective_speed(session, material, progress.current_cycle)
    if effective_speed is None:
        return ForecastResult(
            forecast_date=None,
            overrun_days=None,
            unavailable_reason=ForecastUnavailableReason.NO_SPEED_DATA,
        )

    required_hours = progress.remaining / effective_speed.speed

    limit_date = material.due_date + dt.timedelta(days=FORECAST_ITERATION_CAP_DAYS)
    day_types = calendar_service.resolve_day_types(
        session, today, limit_date, treat_holiday_as_buffer
    )
    daily_hours = _compute_recent_daily_hours(
        session, material.id, today, REQUIRED_SPEED_LOOKBACK_DAYS
    )
    if daily_hours <= 0:
        return ForecastResult(
            forecast_date=None,
            overrun_days=None,
            unavailable_reason=ForecastUnavailableReason.NO_SPEED_DATA,
        )
    coefficients = calendar_service.resolve_load_coefficients(session, goal.id, today, limit_date)

    accumulated = 0.0
    current_date = today
    while accumulated < required_hours:
        if current_date > limit_date:
            return ForecastResult(
                forecast_date=None,
                overrun_days=None,
                unavailable_reason=ForecastUnavailableReason.ITERATION_LIMIT_EXCEEDED,
            )
        if day_types.get(current_date) == DayType.PLAN:
            accumulated += daily_hours * coefficients[current_date]
        current_date += dt.timedelta(days=1)

    forecast_date = current_date - dt.timedelta(days=1)
    overrun_days = (forecast_date - material.due_date).days
    return ForecastResult(
        forecast_date=forecast_date, overrun_days=overrun_days, unavailable_reason=None
    )
