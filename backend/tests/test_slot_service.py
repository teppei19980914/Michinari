"""slot_service のテスト（ロジック・プロンプト編 9章）。

資格試験目標のスロット配分は2026-12に撤廃したため（docs/開発Todo_資格目標スロット撤廃_v1.0.md）、
教材への割当・充足検証（旧 allocate_day・validate_slot_sufficiency 等）のテストは削除した。
本モジュールは読書目標（READING）のリソース配分（R-64）向けに残る取得・算出関数のみを持つ。
"""

import datetime as dt

from app.constants.enums import Environment
from app.models.resource import ResourceSlot, ResourceSlotWeekday
from app.services import slot_service


def _make_slot(
    db_session,
    start_time: dt.time,
    end_time: dt.time,
    environment: Environment,
    weekdays: list[int],
    is_active: bool = True,
) -> ResourceSlot:
    slot = ResourceSlot(
        name="スロット",
        start_time=start_time,
        end_time=end_time,
        environment=environment,
        display_order=1,
        is_active=is_active,
    )
    db_session.add(slot)
    db_session.flush()
    for weekday in weekdays:
        db_session.add(ResourceSlotWeekday(slot_id=slot.id, weekday=weekday))
    db_session.flush()
    return slot


def test_slot_duration_minutes_computed_from_start_and_end():
    slot = ResourceSlot(
        name="s",
        start_time=dt.time(6, 0),
        end_time=dt.time(7, 30),
        environment=Environment.ANY,
        display_order=1,
    )
    assert slot_service.slot_duration_minutes(slot) == 90


def test_compute_total_minutes_for_date_sums_matching_slots(db_session):
    """日dに確保できる時間の総量 total_minutes(d)（9.1）。"""
    slot_a = _make_slot(db_session, dt.time(6, 0), dt.time(7, 0), Environment.ANY, weekdays=[0])
    slot_b = _make_slot(db_session, dt.time(20, 0), dt.time(22, 0), Environment.ANY, weekdays=[0])
    db_session.flush()

    slots_by_weekday = slot_service.group_slots_by_weekday([slot_a, slot_b])
    total_minutes = slot_service.compute_total_minutes_for_date(
        slots_by_weekday, dt.date(2026, 1, 5)
    )

    assert total_minutes == 180  # 60分 + 120分


def test_group_slots_by_weekday_groups_by_applicable_weekday(db_session):
    monday_slot = _make_slot(
        db_session, dt.time(6, 0), dt.time(7, 0), Environment.ANY, weekdays=[0]
    )
    weekend_slot = _make_slot(
        db_session, dt.time(10, 0), dt.time(11, 0), Environment.ANY, weekdays=[5, 6]
    )

    grouped = slot_service.group_slots_by_weekday([monday_slot, weekend_slot])

    assert grouped[0] == [monday_slot]
    assert grouped[5] == [weekend_slot]
    assert grouped[6] == [weekend_slot]
    assert 1 not in grouped


def test_effective_allocation_minutes_caps_at_slot_duration():
    """配分がスロットの連続時間を超える場合（スロット短縮後）は連続時間で頭打ちになること
    （9.1 min(alloc, duration)、仕様書NT-09）。"""
    slot = ResourceSlot(
        name="s",
        start_time=dt.time(6, 0),
        end_time=dt.time(6, 30),
        environment=Environment.ANY,
        display_order=1,
    )

    assert slot_service.effective_allocation_minutes(slot, 120) == 30
    assert slot_service.effective_allocation_minutes(slot, 10) == 10


def test_get_active_slots_excludes_inactive(db_session):
    active = _make_slot(db_session, dt.time(6, 0), dt.time(7, 0), Environment.ANY, weekdays=[0])
    _make_slot(
        db_session, dt.time(8, 0), dt.time(9, 0), Environment.ANY, weekdays=[0], is_active=False
    )

    slots = slot_service.get_active_slots(db_session)

    assert [slot.id for slot in slots] == [active.id]
