import datetime
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.grace import (
    GraceAttendanceCreate,
    GraceAttendanceOut,
    GraceAttendanceUpdate,
    GraceStatus,
)
from app.models.user import UserOut
from app.services.attendance_service import get_attendance_log
from app.services.subject_service import get_subject


def _parse_grace_id(raw_id: str) -> ObjectId:
    """Parse a string ObjectId for grace_attendance or raise 404."""
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grace attendance entry not found.",
        )
    return ObjectId(raw_id)


def _serialize_grace(doc: dict[str, Any]) -> GraceAttendanceOut:
    """Convert a MongoDB grace_attendance document to GraceAttendanceOut."""
    return GraceAttendanceOut(
        id=str(doc["_id"]),
        subject_id=doc["subject_id"],
        attendance_log_id=doc.get("attendance_log_id"),
        date=datetime.date.fromisoformat(doc["date"]),
        reason=doc["reason"],
        status=doc["status"],
        approved_date=doc.get("approved_date"),
        created_at=doc["created_at"],
    )


async def create_grace_entry(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    payload: GraceAttendanceCreate,
) -> GraceAttendanceOut:
    """Create a grace attendance entry scoped to current_user."""
    await get_subject(db, current_user, payload.subject_id)

    if payload.attendance_log_id is not None:
        log = await get_attendance_log(db, current_user, payload.attendance_log_id)
        if log.subject_id != payload.subject_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Attendance log does not belong to the specified subject.",
            )

    now = datetime.datetime.now(datetime.timezone.utc)
    doc = {
        "user_id": current_user.id,
        "subject_id": payload.subject_id,
        "attendance_log_id": payload.attendance_log_id,
        "date": payload.date.isoformat(),
        "reason": payload.reason.strip(),
        "status": payload.status,
        "approved_date": now if payload.status == "approved" else None,
        "created_at": now,
    }
    result = await db["grace_attendance"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_grace(doc)


async def list_grace_entries(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str | None = None,
    grace_status: GraceStatus | None = None,
) -> list[GraceAttendanceOut]:
    """List grace attendance entries owned by current_user."""
    query: dict[str, Any] = {"user_id": current_user.id}
    if subject_id is not None:
        query["subject_id"] = subject_id
    if grace_status is not None:
        query["status"] = grace_status

    cursor = db["grace_attendance"].find(query).sort("date", -1)
    docs = await cursor.to_list(length=None)
    return [_serialize_grace(doc) for doc in docs]


async def get_grace_entry(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    grace_id: str,
) -> GraceAttendanceOut:
    """Get a single grace attendance entry owned by current_user or raise 404."""
    obj_id = _parse_grace_id(grace_id)
    doc = await db["grace_attendance"].find_one({"_id": obj_id, "user_id": current_user.id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grace attendance entry not found.",
        )
    return _serialize_grace(doc)


async def update_grace_entry(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    grace_id: str,
    payload: GraceAttendanceUpdate,
) -> GraceAttendanceOut:
    """Update or approve/reject a grace attendance entry owned by current_user."""
    obj_id = _parse_grace_id(grace_id)
    existing = await db["grace_attendance"].find_one({"_id": obj_id, "user_id": current_user.id})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grace attendance entry not found.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "reason" in updates and updates["reason"] is not None:
        updates["reason"] = updates["reason"].strip()
    if "date" in updates and updates["date"] is not None:
        updates["date"] = updates["date"].isoformat()
    if "status" in updates and updates["status"] is not None:
        if updates["status"] == "approved":
            if existing.get("status") != "approved":
                updates["approved_date"] = datetime.datetime.now(datetime.timezone.utc)
        else:
            updates["approved_date"] = None

    if not updates:
        return _serialize_grace(existing)

    await db["grace_attendance"].update_one(
        {"_id": obj_id, "user_id": current_user.id},
        {"$set": updates},
    )
    return await get_grace_entry(db, current_user, grace_id)


async def delete_grace_entry(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    grace_id: str,
    confirm: bool = False,
) -> None:
    """Delete a grace attendance entry.

    Approved entries require confirm=True; otherwise raises 409 Conflict.
    """
    obj_id = _parse_grace_id(grace_id)
    doc = await db["grace_attendance"].find_one({"_id": obj_id, "user_id": current_user.id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grace attendance entry not found.",
        )

    if doc.get("status") == "approved" and not confirm:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Deleting an approved grace entry requires confirm=true.",
        )

    await db["grace_attendance"].delete_one({"_id": obj_id, "user_id": current_user.id})
