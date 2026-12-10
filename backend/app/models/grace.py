import datetime
from typing import Literal
from pydantic import BaseModel, Field

GraceStatus = Literal["pending", "approved", "rejected"]


class GraceAttendanceCreate(BaseModel):
    """Request schema to create a grace attendance entry."""

    subject_id: str = Field(min_length=1)
    attendance_log_id: str | None = Field(default=None, min_length=1)
    date: datetime.date
    reason: str = Field(min_length=1, max_length=300)
    status: GraceStatus = "pending"


class GraceAttendanceUpdate(BaseModel):
    """Request schema to update or approve/reject a grace attendance entry."""

    status: GraceStatus | None = None
    reason: str | None = Field(default=None, min_length=1, max_length=300)
    date: datetime.date | None = None


class GraceAttendanceOut(BaseModel):
    """Public grace attendance representation."""

    id: str
    subject_id: str
    attendance_log_id: str | None = None
    date: datetime.date
    reason: str
    status: GraceStatus
    approved_date: datetime.datetime | None = None
    created_at: datetime.datetime
