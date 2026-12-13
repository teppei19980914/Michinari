"""スロットの取得・配分可能時間の算出（設計書 ロジック・プロンプト編 9章）。

割当の算出は分（整数）で行う。時間（hour）への換算は表示・速度算出の直前にのみ行う
（services/duration.py、仕様書6.3）。

資格目標（EXAM）のスロット配分は2026-12に撤廃された。本モジュールは読書目標（READING）の
リソース配分（R-64）向けに存続する。
"""

import datetime as dt
from collections import defaultdict

from sqlalchemy.orm import Session, joinedload

from app.models.resource import ResourceSlot

#: 1分あたりの秒数（スロットの連続時間を分へ換算する際の除数）。
_SECONDS_PER_MINUTE = 60


def get_active_slots(session: Session) -> list[ResourceSlot]:
    """有効なスロットを、適用曜日を含めて取得する。"""
    return (
        session.query(ResourceSlot)
        .options(joinedload(ResourceSlot.weekdays))
        .filter(ResourceSlot.is_active.is_(True))
        .all()
    )


def group_slots_by_weekday(slots: list[ResourceSlot]) -> dict[int, list[ResourceSlot]]:
    """スロットを適用曜日ごとにグルーピングする。"""
    grouped: dict[int, list[ResourceSlot]] = defaultdict(list)
    for slot in slots:
        for weekday_row in slot.weekdays:
            grouped[weekday_row.weekday].append(slot)
    return grouped


def slot_duration_minutes(slot: ResourceSlot) -> int:
    """スロットの連続時間を分単位で算出する（保存しない、9.1）。"""
    start = dt.datetime.combine(dt.date.min, slot.start_time)
    end = dt.datetime.combine(dt.date.min, slot.end_time)
    return int((end - start).total_seconds() // _SECONDS_PER_MINUTE)


def compute_total_minutes_for_date(
    slots_by_weekday: dict[int, list[ResourceSlot]], target_date: dt.date
) -> int:
    """日 d に確保できる時間の総量 total_minutes(d)（9.1）。"""
    return sum(slot_duration_minutes(s) for s in slots_by_weekday.get(target_date.weekday(), []))


def effective_allocation_minutes(slot: ResourceSlot, allocated_minutes: int) -> int:
    """スロット s から目標へ実際に割り当てられる分数 min(alloc(g, s), duration(s))（9.1）。

    配分の設定後にスロットを短縮すると alloc > duration となりうる（仕様書NT-09。この状態は
    警告のみで保存を許容するため、算出側で安全に丸める必要がある）。
    """
    return min(allocated_minutes, slot_duration_minutes(slot))
