import datetime
from typing import Literal
from pydantic import BaseModel, Field

AttendanceStatus = Literal["present", "absent", "excused", "cancelled"]


class AttendanceLogCreate(BaseModel):
    """Request schema to record an attendance log entry."""

    subject_id: str = Field(min_length=1)
    date: datetime.date
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=500)


class AttendanceLogUpdate(BaseModel):
    """Request schema to partially update an attendance log entry."""

    subject_id: str | None = Field(default=None, min_length=1)
    date: datetime.date | None = None
    status: AttendanceStatus | None = None
    note: str | None = Field(default=None, max_length=500)


class AttendanceLogOut(BaseModel):
    """Public attendance log representation."""

    id: str
    subject_id: str
    date: datetime.date
    status: AttendanceStatus
    note: str | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
