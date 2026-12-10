from pydantic import BaseModel


class AttendanceStats(BaseModel):
    """Computed attendance statistics and bunk/recovery projections."""

    subject_id: str | None = None
    subject_name: str | None = None
    target_percentage: float
    excused_policy: str = "excluded_from_total"
    present_count: int
    absent_count: int
    excused_count: int
    cancelled_count: int
    counted_sessions: int
    current_percentage: float
    approved_grace_count: int = 0
    pending_grace_count: int = 0
    official_percentage: float = 0.0
    projected_percentage: float = 0.0
    is_above_target: bool
    bunk_buffer: int
    classes_needed: int | None


class OverallAttendanceStats(BaseModel):
    """Aggregated attendance stats across all subjects for a user."""

    overall: AttendanceStats
    subjects: list[AttendanceStats]
