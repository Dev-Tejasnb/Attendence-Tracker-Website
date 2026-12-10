from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_database
from app.models.grace import (
    GraceAttendanceCreate,
    GraceAttendanceOut,
    GraceAttendanceUpdate,
    GraceStatus,
)
from app.models.user import UserOut
from app.services.auth_service import get_current_user
from app.services.grace_service import (
    create_grace_entry,
    delete_grace_entry,
    get_grace_entry,
    list_grace_entries,
    update_grace_entry,
)

router = APIRouter(prefix="/grace", tags=["grace"])


@router.post("", response_model=GraceAttendanceOut, status_code=status.HTTP_201_CREATED)
async def create_grace_endpoint(
    payload: GraceAttendanceCreate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> GraceAttendanceOut:
    """Create a grace attendance entry for the authenticated user."""
    return await create_grace_entry(db, current_user, payload)


@router.get("", response_model=list[GraceAttendanceOut])
async def list_grace_endpoint(
    subject_id: str | None = Query(default=None),
    status_filter: GraceStatus | None = Query(default=None, alias="status"),
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> list[GraceAttendanceOut]:
    """List grace attendance entries belonging to the authenticated user."""
    return await list_grace_entries(
        db,
        current_user,
        subject_id=subject_id,
        grace_status=status_filter,
    )


@router.get("/{grace_id}", response_model=GraceAttendanceOut)
async def get_grace_endpoint(
    grace_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> GraceAttendanceOut:
    """Get a single grace attendance entry belonging to the authenticated user."""
    return await get_grace_entry(db, current_user, grace_id)


@router.patch("/{grace_id}", response_model=GraceAttendanceOut)
async def update_grace_endpoint(
    grace_id: str,
    payload: GraceAttendanceUpdate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> GraceAttendanceOut:
    """Update or approve/reject a grace attendance entry belonging to current_user."""
    return await update_grace_entry(db, current_user, grace_id, payload)


@router.delete("/{grace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_grace_endpoint(
    grace_id: str,
    confirm: bool = Query(default=False),
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> None:
    """Delete a grace attendance entry (approved entries require confirm=true)."""
    await delete_grace_entry(db, current_user, grace_id, confirm=confirm)
