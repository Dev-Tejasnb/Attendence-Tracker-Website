from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

Weekday = Literal["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class SubjectCreate(BaseModel):
    """Request schema to create a new subject."""

    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=32)
    target_percentage: float | None = Field(default=None, gt=0.0, le=100.0)
    schedule_days: list[Weekday] = Field(default_factory=list)
    color: str | None = Field(default=None, max_length=32)


class SubjectUpdate(BaseModel):
    """Request schema to partially update a subject."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=32)
    target_percentage: float | None = Field(default=None, gt=0.0, le=100.0)
    schedule_days: list[Weekday] | None = None
    color: str | None = Field(default=None, max_length=32)


class SubjectOut(BaseModel):
    """Public subject representation."""

    id: str
    name: str
    code: str | None = None
    target_percentage: float
    schedule_days: list[Weekday]
    color: str | None = None
    created_at: datetime
    updated_at: datetime
