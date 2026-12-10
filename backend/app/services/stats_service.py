from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from typing import Any
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.stats import AttendanceStats, OverallAttendanceStats
from app.models.user import UserOut
from app.services.subject_service import get_subject, list_subjects


def _compute_buffer_and_recovery(
    present: int,
    counted: int,
    target_percentage: float,
) -> tuple[bool, int, int | None]:
    """Compute (is_above_target, bunk_buffer, classes_needed) using exact Decimal math."""
    if counted == 0:
        return False, 0, 0

    p = Decimal(present)
    n = Decimal(counted)
    t = Decimal(str(target_percentage))
    hundred = Decimal(100)

    if p * hundred >= t * n:
        bunk_buffer = int(
            ((p * hundred - t * n) / t).to_integral_value(rounding=ROUND_FLOOR)
        )
        return True, bunk_buffer, 0

    if t >= hundred:
        return False, 0, None

    classes_needed = int(
        ((t * n - p * hundred) / (hundred - t)).to_integral_value(rounding=ROUND_CEILING)
    )
    return False, 0, classes_needed


def _apply_grace_entries(
    logs: list[dict[str, Any]],
    grace_docs: list[dict[str, Any]],
) -> tuple[int, int]:
    """Return (extra_present, extra_total) from grace entries without double-counting."""
    logs_by_id = {str(doc["_id"]): doc for doc in logs if "_id" in doc}
    claimed_absent_ids: set[str] = set()
    present_dates: set[str] = {
        doc["date"] for doc in logs if doc.get("status") == "present"
    }
    absent_ids_by_date: dict[str, list[str]] = {}
    for doc in logs:
        if doc.get("status") == "absent" and "_id" in doc:
            absent_ids_by_date.setdefault(doc["date"], []).append(str(doc["_id"]))

    extra_present = 0
    extra_total = 0

    for grace in grace_docs:
        linked_id = grace.get("attendance_log_id")
        if linked_id is not None:
            linked_log = logs_by_id.get(linked_id)
            if (
                linked_log is not None
                and linked_log.get("status") == "absent"
                and linked_id not in claimed_absent_ids
            ):
                claimed_absent_ids.add(linked_id)
                extra_present += 1
            continue

        grace_date = grace["date"]
        unclaimed = [
            lid for lid in absent_ids_by_date.get(grace_date, [])
            if lid not in claimed_absent_ids
        ]
        if unclaimed:
            claimed_absent_ids.add(unclaimed[0])
            extra_present += 1
        elif grace_date not in present_dates:
            extra_present += 1
            extra_total += 1

    return extra_present, extra_total


def compute_attendance_stats(
    *,
    present: int,
    absent: int,
    excused: int,
    cancelled: int,
    target_percentage: float,
    approved_grace_count: int = 0,
    pending_grace_count: int = 0,
    approved_extra_present: int = 0,
    approved_extra_total: int = 0,
    projected_extra_present: int = 0,
    projected_extra_total: int = 0,
    subject_id: str | None = None,
    subject_name: str | None = None,
) -> AttendanceStats:
    """Compute attendance percentage, grace-adjusted percentages, bunk buffer, and recovery.

    Cancelled and excused sessions are excluded from counted_sessions
    (counted_sessions = present + absent) and reported under
    excused_policy = "excluded_from_total".
    """
    counted_sessions = present + absent
    current_percentage = (
        round((present / counted_sessions) * 100.0, 2) if counted_sessions > 0 else 0.0
    )

    official_present = present + approved_extra_present
    official_total = counted_sessions + approved_extra_total
    official_percentage = (
        round((official_present / official_total) * 100.0, 2) if official_total > 0 else 0.0
    )

    projected_present = present + projected_extra_present
    projected_total = counted_sessions + projected_extra_total
    projected_percentage = (
        round((projected_present / projected_total) * 100.0, 2) if projected_total > 0 else 0.0
    )

    is_above_target, bunk_buffer, classes_needed = _compute_buffer_and_recovery(
        official_present,
        official_total,
        target_percentage,
    )

    return AttendanceStats(
        subject_id=subject_id,
        subject_name=subject_name,
        target_percentage=target_percentage,
        excused_policy="excluded_from_total",
        present_count=present,
        absent_count=absent,
        excused_count=excused,
        cancelled_count=cancelled,
        counted_sessions=counted_sessions,
        current_percentage=current_percentage,
        approved_grace_count=approved_grace_count,
        pending_grace_count=pending_grace_count,
        official_percentage=official_percentage,
        projected_percentage=projected_percentage,
        is_above_target=is_above_target,
        bunk_buffer=bunk_buffer,
        classes_needed=classes_needed,
    )


def _tally_logs(docs: list[dict[str, Any]]) -> tuple[int, int, int, int]:
    """Count present, absent, excused, and cancelled logs."""
    present = sum(1 for d in docs if d["status"] == "present")
    absent = sum(1 for d in docs if d["status"] == "absent")
    excused = sum(1 for d in docs if d["status"] == "excused")
    cancelled = sum(1 for d in docs if d["status"] == "cancelled")
    return present, absent, excused, cancelled


def _compute_subject_stats_from_docs(
    *,
    logs: list[dict[str, Any]],
    grace_docs: list[dict[str, Any]],
    target_percentage: float,
    subject_id: str | None = None,
    subject_name: str | None = None,
) -> tuple[AttendanceStats, int, int, int, int]:
    """Compute AttendanceStats and return raw grace adjustments for aggregation."""
    present, absent, excused, cancelled = _tally_logs(logs)
    approved_docs = [g for g in grace_docs if g.get("status") == "approved"]
    pending_docs = [g for g in grace_docs if g.get("status") == "pending"]

    app_ep, app_et = _apply_grace_entries(logs, approved_docs)
    proj_ep, proj_et = _apply_grace_entries(logs, approved_docs + pending_docs)

    stats = compute_attendance_stats(
        present=present,
        absent=absent,
        excused=excused,
        cancelled=cancelled,
        target_percentage=target_percentage,
        approved_grace_count=len(approved_docs),
        pending_grace_count=len(pending_docs),
        approved_extra_present=app_ep,
        approved_extra_total=app_et,
        projected_extra_present=proj_ep,
        projected_extra_total=proj_et,
        subject_id=subject_id,
        subject_name=subject_name,
    )
    return stats, app_ep, app_et, proj_ep, proj_et


async def get_subject_stats(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
    subject_id: str,
) -> AttendanceStats:
    """Compute attendance stats (including grace attendance) for a single subject."""
    subject = await get_subject(db, current_user, subject_id)
    logs = await db["attendance_logs"].find(
        {"user_id": current_user.id, "subject_id": subject.id}
    ).to_list(length=None)
    grace_docs = await db["grace_attendance"].find(
        {"user_id": current_user.id, "subject_id": subject.id}
    ).to_list(length=None)

    stats, *_ = _compute_subject_stats_from_docs(
        logs=logs,
        grace_docs=grace_docs,
        target_percentage=subject.target_percentage,
        subject_id=subject.id,
        subject_name=subject.name,
    )
    return stats


async def get_overall_stats(
    db: AsyncIOMotorDatabase,
    current_user: UserOut,
) -> OverallAttendanceStats:
    """Compute per-subject and overall attendance stats for current_user."""
    subjects = await list_subjects(db, current_user)
    all_logs = await db["attendance_logs"].find({"user_id": current_user.id}).to_list(length=None)
    all_grace = await db["grace_attendance"].find({"user_id": current_user.id}).to_list(length=None)

    logs_by_subject: dict[str, list[dict[str, Any]]] = {}
    for doc in all_logs:
        logs_by_subject.setdefault(doc["subject_id"], []).append(doc)

    grace_by_subject: dict[str, list[dict[str, Any]]] = {}
    for g in all_grace:
        grace_by_subject.setdefault(g["subject_id"], []).append(g)

    subject_stats: list[AttendanceStats] = []
    tot_p = tot_a = tot_e = tot_c = 0
    tot_app_cnt = tot_pend_cnt = 0
    tot_app_ep = tot_app_et = tot_proj_ep = tot_proj_et = 0

    for subj in subjects:
        subj_logs = logs_by_subject.get(subj.id, [])
        subj_grace = grace_by_subject.get(subj.id, [])
        stats, app_ep, app_et, proj_ep, proj_et = _compute_subject_stats_from_docs(
            logs=subj_logs,
            grace_docs=subj_grace,
            target_percentage=subj.target_percentage,
            subject_id=subj.id,
            subject_name=subj.name,
        )
        subject_stats.append(stats)
        tot_p += stats.present_count
        tot_a += stats.absent_count
        tot_e += stats.excused_count
        tot_c += stats.cancelled_count
        tot_app_cnt += stats.approved_grace_count
        tot_pend_cnt += stats.pending_grace_count
        tot_app_ep += app_ep
        tot_app_et += app_et
        tot_proj_ep += proj_ep
        tot_proj_et += proj_et

    overall = compute_attendance_stats(
        present=tot_p,
        absent=tot_a,
        excused=tot_e,
        cancelled=tot_c,
        target_percentage=current_user.target_percentage,
        approved_grace_count=tot_app_cnt,
        pending_grace_count=tot_pend_cnt,
        approved_extra_present=tot_app_ep,
        approved_extra_total=tot_app_et,
        projected_extra_present=tot_proj_ep,
        projected_extra_total=tot_proj_et,
    )
    return OverallAttendanceStats(overall=overall, subjects=subject_stats)
