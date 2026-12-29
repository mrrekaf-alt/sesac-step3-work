from datetime import datetime
import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.schemas import (
    IdolListResponse,
    IdolProfileResponse,
    ScheduleListResponse,
)
from app.core.deps import get_database
from app.services.idol_service import get_idol_list, get_idol_profile
from app.services.schedule_service import get_idol_schedules


router = APIRouter(prefix="/idols", tags=["아이돌"])


@router.get("", response_model=IdolListResponse)
def read_idols(
    connection: sqlite3.Connection = Depends(get_database),
) -> IdolListResponse:
    return {"idols": get_idol_list(connection)}


@router.get("/{idol_number}", response_model=IdolProfileResponse)
def read_idol(
    idol_number: int,
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    idol = get_idol_profile(connection, idol_number)
    if idol is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return idol


@router.get("/{idol_number}/schedules", response_model=ScheduleListResponse)
def read_idol_schedules(
    idol_number: int,
    month: str | None = Query(default=None, description="일정을 거를 달(YYYY-MM)"),
    connection: sqlite3.Connection = Depends(get_database),
) -> ScheduleListResponse:
    if month is not None:
        try:
            parsed_month = datetime.strptime(month, "%Y-%m")
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="month는 YYYY-MM 형식이어야 합니다.",
            ) from error
        if parsed_month.strftime("%Y-%m") != month:
            raise HTTPException(
                status_code=422,
                detail="month는 YYYY-MM 형식이어야 합니다.",
            )

    schedules = get_idol_schedules(connection, idol_number, month)
    if schedules is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return {"schedules": schedules}
