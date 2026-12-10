from datetime import date, datetime, timezone
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.attendance import (
    AttendanceLogCreate,
    AttendanceLogOut,
    AttendanceLogUpdate,
    AttendanceStatus,
)
from app.models.user import UserOut
from app.services.subject_service import get_subject


def _parse_log_id(raw_id: str) -> ObjectId:
    """Parse a string ObjectId for attendance_logs or raise 404."""
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance log not found.",
        )
    return ObjectId(raw_id)


def _serialize_log(doc: dict[str, Any]) -> AttendanceLogOut:
    """Convert a MongoDB attendance_log document to AttendanceLogOut."""
    return AttendanceLogOut(
        id=str(doc["_id"]),
        subject_id=doc["subject_id"],
        date=date.fromisoformat(doc["date"]),
        status=doc["status"],
        note=doc.get("note"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_attendance_log(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    payload: AttendanceLogCreate,
) -> AttendanceLogOut:
    """Create an attendance log after verifying subject ownership."""
    await get_subject(db, current_user, payload.subject_id)

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user.id,
        "subject_id": payload.subject_id,
        "date": payload.date.isoformat(),
        "status": payload.status,
        "note": payload.note.strip() if payload.note else None,
        "created_at": now,
        "updated_at": now,
    }
    result = await db["attendance_logs"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_log(doc)


async def list_attendance_logs(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    log_status: AttendanceStatus | None = None,
) -> list[AttendanceLogOut]:
    """List attendance logs owned by current_user with optional filters."""
    query: dict[str, Any] = {"user_id": current_user.id}
    if subject_id is not None:
        query["subject_id"] = subject_id
    if log_status is not None:
        query["status"] = log_status
    if start_date is not None or end_date is not None:
        date_filter: dict[str, str] = {}
        if start_date is not None:
            date_filter["$gte"] = start_date.isoformat()
        if end_date is not None:
            date_filter["$lte"] = end_date.isoformat()
        query["date"] = date_filter

    cursor = db["attendance_logs"].find(query).sort("date", -1)
    docs = await cursor.to_list(length=None)
    return [_serialize_log(doc) for doc in docs]


async def get_attendance_log(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    log_id: str,
) -> AttendanceLogOut:
    """Get a single attendance log owned by current_user or raise 404."""
    obj_id = _parse_log_id(log_id)
    doc = await db["attendance_logs"].find_one({"_id": obj_id, "user_id": current_user.id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance log not found.",
        )
    return _serialize_log(doc)


async def update_attendance_log(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    log_id: str,
    payload: AttendanceLogUpdate,
) -> AttendanceLogOut:
    """Update an attendance log owned by current_user or raise 404."""
    obj_id = _parse_log_id(log_id)
    updates = payload.model_dump(exclude_unset=True)

    if "subject_id" in updates and updates["subject_id"] is not None:
        await get_subject(db, current_user, updates["subject_id"])
    if "date" in updates and updates["date"] is not None:
        updates["date"] = updates["date"].isoformat()
    if "note" in updates and updates["note"] is not None:
        updates["note"] = updates["note"].strip() or None

    if not updates:
        return await get_attendance_log(db, current_user, log_id)

    updates["updated_at"] = datetime.now(timezone.utc)
    result = await db["attendance_logs"].update_one(
        {"_id": obj_id, "user_id": current_user.id},
        {"$set": updates},
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance log not found.",
        )

    return await get_attendance_log(db, current_user, log_id)


async def delete_attendance_log(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    log_id: str,
) -> None:
    """Delete an attendance log owned by current_user or raise 404."""
    obj_id = _parse_log_id(log_id)
    result = await db["attendance_logs"].delete_one({"_id": obj_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance log not found.",
        )
