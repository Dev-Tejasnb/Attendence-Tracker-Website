from datetime import date
from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_database
from app.models.attendance import (
    AttendanceLogCreate,
    AttendanceLogOut,
    AttendanceLogUpdate,
    AttendanceStatus,
)
from app.models.stats import OverallAttendanceStats
from app.models.user import UserOut
from app.services.attendance_service import (
    create_attendance_log,
    delete_attendance_log,
    get_attendance_log,
    list_attendance_logs,
    update_attendance_log,
)
from app.services.auth_service import get_current_user
from app.services.stats_service import get_overall_stats

router = APIRouter(prefix="/attendance", tags=["attendance"])
logs_alias_router = APIRouter(prefix="/attendance-logs", tags=["attendance"])


@router.post("", response_model=AttendanceLogOut, status_code=status.HTTP_201_CREATED)
async def create_attendance_endpoint(
    payload: AttendanceLogCreate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AttendanceLogOut:
    """Record an attendance log entry for the authenticated user."""
    return await create_attendance_log(db, current_user, payload)


@router.get("", response_model=list[AttendanceLogOut])
async def list_attendance_endpoint(
    subject_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    status_filter: AttendanceStatus | None = Query(default=None, alias="status"),
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> list[AttendanceLogOut]:
    """List attendance logs belonging to the authenticated user."""
    return await list_attendance_logs(
        db,
        current_user,
        subject_id=subject_id,
        start_date=start_date,
        end_date=end_date,
        log_status=status_filter,
    )


@router.get("/stats", response_model=OverallAttendanceStats)
async def get_overall_stats_endpoint(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> OverallAttendanceStats:
    """Get overall and per-subject attendance stats for the authenticated user."""
    return await get_overall_stats(db, current_user)


@router.get("/{log_id}", response_model=AttendanceLogOut)
async def get_attendance_endpoint(
    log_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AttendanceLogOut:
    """Get a single attendance log belonging to the authenticated user."""
    return await get_attendance_log(db, current_user, log_id)


@router.patch("/{log_id}", response_model=AttendanceLogOut)
async def update_attendance_endpoint(
    log_id: str,
    payload: AttendanceLogUpdate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AttendanceLogOut:
    """Update an attendance log belonging to the authenticated user."""
    return await update_attendance_log(db, current_user, log_id, payload)


@router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attendance_endpoint(
    log_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> None:
    """Delete an attendance log belonging to the authenticated user."""
    await delete_attendance_log(db, current_user, log_id)


@logs_alias_router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attendance_log_alias_endpoint(
    log_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> None:
    """Delete an attendance log via /attendance-logs/{log_id}."""
    await delete_attendance_log(db, current_user, log_id)
