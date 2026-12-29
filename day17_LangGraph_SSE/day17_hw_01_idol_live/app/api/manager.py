import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_manager
from app.api.schemas import ScheduleCreate, ScheduleItem
from app.core.deps import get_database
from app.services.manager_service import ScheduleConflictError, create_schedule


router = APIRouter(
    prefix="/manager",
    tags=["매니저"],
    dependencies=[Depends(require_manager)],
)


@router.post(
    "/schedules",
    response_model=ScheduleItem,
    status_code=status.HTTP_201_CREATED,
)
def register_schedule(
    request: ScheduleCreate,
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    try:
        schedule = create_schedule(
            connection,
            request.idol_number,
            request.title,
            request.kind,
            request.starts_at,
        )
    except ScheduleConflictError as error:
        raise HTTPException(status_code=409, detail="같은 시각에 일정이 이미 있습니다.") from error
    if schedule is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return schedule
