from datetime import datetime, timezone
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.subject import SubjectCreate, SubjectOut, SubjectUpdate
from app.models.user import UserOut


def _parse_object_id(raw_id: str) -> ObjectId:
    """Parse a string ObjectId or raise 404 to avoid leaking existence."""
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    return ObjectId(raw_id)


def _serialize_subject(doc: dict[str, Any]) -> SubjectOut:
    """Convert a MongoDB subject document to SubjectOut."""
    return SubjectOut(
        id=str(doc["_id"]),
        name=doc["name"],
        code=doc.get("code"),
        target_percentage=doc["target_percentage"],
        schedule_days=doc.get("schedule_days", []),
        color=doc.get("color"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_subject(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    payload: SubjectCreate,
) -> SubjectOut:
    """Create a subject owned by current_user."""
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user.id,
        "name": payload.name.strip(),
        "code": payload.code.strip() if payload.code else None,
        "target_percentage": (
            payload.target_percentage
            if payload.target_percentage is not None
            else current_user.target_percentage
        ),
        "schedule_days": list(payload.schedule_days),
        "color": payload.color.strip() if payload.color else None,
        "created_at": now,
        "updated_at": now,
    }
    result = await db["subjects"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_subject(doc)


async def list_subjects(db: AsyncIOMotorDatabase, current_user: UserOut) -> list[SubjectOut]:
    """List all subjects belonging to current_user."""
    cursor = db["subjects"].find({"user_id": current_user.id}).sort("name", 1)
    docs = await cursor.to_list(length=None)
    return [_serialize_subject(doc) for doc in docs]


async def get_subject(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str,
) -> SubjectOut:
    """Get a single subject owned by current_user or raise 404."""
    obj_id = _parse_object_id(subject_id)
    doc = await db["subjects"].find_one({"_id": obj_id, "user_id": current_user.id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    return _serialize_subject(doc)


async def update_subject(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str,
    payload: SubjectUpdate,
) -> SubjectOut:
    """Update a subject owned by current_user or raise 404."""
    obj_id = _parse_object_id(subject_id)
    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()
    if "code" in updates and updates["code"] is not None:
        updates["code"] = updates["code"].strip() or None
    if "color" in updates and updates["color"] is not None:
        updates["color"] = updates["color"].strip() or None

    if not updates:
        return await get_subject(db, current_user, subject_id)

    updates["updated_at"] = datetime.now(timezone.utc)
    result = await db["subjects"].update_one(
        {"_id": obj_id, "user_id": current_user.id},
        {"$set": updates},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    return await get_subject(db, current_user, subject_id)


async def delete_subject(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str,
) -> None:
    """Delete a subject and its attendance logs for current_user or raise 404."""
    obj_id = _parse_object_id(subject_id)
    result = await db["subjects"].delete_one({"_id": obj_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    await db["attendance_logs"].delete_many({"user_id": current_user.id, "subject_id": subject_id})
    await db["grace_attendance"].delete_many({"user_id": current_user.id, "subject_id": subject_id})
