"""曜日別の日種別既定値・1日の境界時刻・祝日の扱いのAPI（データ構造編6.2）。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants.enums import DayType
from app.database import get_db
from app.schemas.resource import (
    DayBoundaryHourRead,
    DayBoundaryHourUpdate,
    HolidayTreatAsBufferRead,
    HolidayTreatAsBufferUpdate,
)
from app.services import resource_service

router = APIRouter(tags=["resources"])


@router.get("/resources/day-type-defaults", response_model=dict[int, DayType])
def get_day_type_defaults(session: Session = Depends(get_db)) -> dict[int, DayType]:
    return resource_service.get_day_type_defaults(session)


@router.put("/resources/day-type-defaults", response_model=dict[int, DayType])
def update_day_type_defaults(
    payload: dict[int, DayType], session: Session = Depends(get_db)
) -> dict[int, DayType]:
    updated = resource_service.update_day_type_defaults(session, payload)
    session.commit()
    return updated


@router.get("/resources/day-boundary-hour", response_model=DayBoundaryHourRead)
def get_day_boundary_hour(session: Session = Depends(get_db)) -> DayBoundaryHourRead:
    return DayBoundaryHourRead(day_boundary_hour=resource_service.get_day_boundary_hour(session))


@router.put("/resources/day-boundary-hour", response_model=DayBoundaryHourRead)
def update_day_boundary_hour(
    payload: DayBoundaryHourUpdate, session: Session = Depends(get_db)
) -> DayBoundaryHourRead:
    hour = resource_service.update_day_boundary_hour(session, payload.day_boundary_hour)
    session.commit()
    return DayBoundaryHourRead(day_boundary_hour=hour)


@router.get("/resources/holiday-treat-as-buffer", response_model=HolidayTreatAsBufferRead)
def get_holiday_treat_as_buffer(session: Session = Depends(get_db)) -> HolidayTreatAsBufferRead:
    return HolidayTreatAsBufferRead(
        treat_as_buffer=resource_service.get_holiday_treat_as_buffer(session)
    )


@router.put("/resources/holiday-treat-as-buffer", response_model=HolidayTreatAsBufferRead)
def update_holiday_treat_as_buffer(
    payload: HolidayTreatAsBufferUpdate, session: Session = Depends(get_db)
) -> HolidayTreatAsBufferRead:
    treat_as_buffer = resource_service.update_holiday_treat_as_buffer(
        session, payload.treat_as_buffer
    )
    session.commit()
    return HolidayTreatAsBufferRead(treat_as_buffer=treat_as_buffer)
