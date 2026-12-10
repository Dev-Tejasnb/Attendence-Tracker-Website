from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_database
from app.models.stats import AttendanceStats
from app.models.subject import SubjectCreate, SubjectOut, SubjectUpdate
from app.models.user import UserOut
from app.services.auth_service import get_current_user
from app.services.stats_service import get_subject_stats
from app.services.subject_service import (
    create_subject,
    delete_subject,
    get_subject,
    list_subjects,
    update_subject,
)

router = APIRouter(prefix="/subjects", tags=["subjects"])


@router.post("", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
async def create_subject_endpoint(
    payload: SubjectCreate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SubjectOut:
    """Create a subject for the authenticated user."""
    return await create_subject(db, current_user, payload)


@router.get("", response_model=list[SubjectOut])
async def list_subjects_endpoint(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> list[SubjectOut]:
    """List all subjects belonging to the authenticated user."""
    return await list_subjects(db, current_user)


@router.get("/{subject_id}", response_model=SubjectOut)
async def get_subject_endpoint(
    subject_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SubjectOut:
    """Get a single subject belonging to the authenticated user."""
    return await get_subject(db, current_user, subject_id)


@router.get("/{subject_id}/stats", response_model=AttendanceStats)
async def get_subject_stats_endpoint(
    subject_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AttendanceStats:
    """Get attendance stats and bunk/recovery math for a subject."""
    return await get_subject_stats(db, current_user, subject_id)


@router.patch("/{subject_id}", response_model=SubjectOut)
async def update_subject_endpoint(
    subject_id: str,
    payload: SubjectUpdate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SubjectOut:
    """Update a subject belonging to the authenticated user."""
    return await update_subject(db, current_user, subject_id, payload)


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject_endpoint(
    subject_id: str,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> None:
    """Delete a subject and its attendance logs for the authenticated user."""
    await delete_subject(db, current_user, subject_id)
