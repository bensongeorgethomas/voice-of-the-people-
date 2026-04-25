# analytics.py — /analytics, /stats, /workers, /users routes + advanced analytics helpers
# Extracted from main.py with zero logic changes.

import statistics
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

import models
from deps import (
    get_current_user,
    get_db,
    is_admin_or_approved_municipal,
    APPROVAL_APPROVED,
    APPROVAL_REJECTED,
)
from intelligence import _to_admin_complaint_record
from municipal_locations import MUNICIPAL_LOCATIONS
from reports import _get_or_build_analysis, _report_resolution_hours
from schemas import MunicipalApprovalAction, MunicipalApprovalRequest, UserOut

from ai.civic_intelligence import get_admin_insights, get_nearby_municipal_locations

router = APIRouter(tags=["analytics"])


# ---------------------------------------------------------------------------
# Analytics constants
# ---------------------------------------------------------------------------

ANALYTICS_BACKLOG_BUCKETS = [
    ("0-2 days", 0, 2),
    ("3-7 days", 3, 7),
    ("8-14 days", 8, 14),
    ("15-30 days", 15, 30),
    ("31+ days", 31, None),
]
SLA_HOURS_BY_PRIORITY = {
    models.Priority.HIGH.value: 24.0,
    models.Priority.MEDIUM.value: 48.0,
    models.Priority.LOW.value: 72.0,
}
DEFAULT_WORKER_CAPACITY = 5


# ---------------------------------------------------------------------------
# Analytics helper functions
# ---------------------------------------------------------------------------

def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _resolve_report_ward(
    report: models.Report, cache: Dict[Tuple[float, float], str]
) -> str:
    if report.lat is None or report.long is None:
        return "Unknown"

    cache_key = (round(float(report.lat), 3), round(float(report.long), 3))
    cached = cache.get(cache_key)
    if cached:
        return cached

    ward_name = "Unknown"
    try:
        nearby = get_nearby_municipal_locations(
            float(report.lat),
            float(report.long),
            MUNICIPAL_LOCATIONS,
            limit=1,
        )
        if nearby:
            ward_name = str(nearby[0].get("name") or "Unknown")
    except Exception:
        ward_name = f"Zone {round(float(report.lat), 2)},{round(float(report.long), 2)}"

    cache[cache_key] = ward_name
    return ward_name


def _bucketize_backlog_age(age_days: float) -> str:
    for label, min_days, max_days in ANALYTICS_BACKLOG_BUCKETS:
        if age_days < min_days:
            continue
        if max_days is None or age_days <= max_days:
            return label
    return ANALYTICS_BACKLOG_BUCKETS[-1][0]


def _median_or_none(values: List[float]) -> Optional[float]:
    if not values:
        return None
    return float(statistics.median(values))


def _safe_priority_key(priority: Any) -> str:
    if isinstance(priority, models.Priority):
        return priority.value
    value = str(priority or models.Priority.LOW.value).strip().lower()
    if value == models.Priority.HIGH.value.lower():
        return models.Priority.HIGH.value
    if value == models.Priority.MEDIUM.value.lower():
        return models.Priority.MEDIUM.value
    return models.Priority.LOW.value


def _season_from_month(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Spring"
    if month in (6, 7, 8):
        return "Summer"
    return "Fall"


def _compute_advanced_admin_analytics(
    reports: List[models.Report],
    workers: List[models.User],
) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    ward_cache: Dict[Tuple[float, float], str] = {}
    ward_resolution_hours: Dict[str, List[float]] = {}
    backlog_counts: Dict[str, int] = {label: 0 for label, _, _ in ANALYTICS_BACKLOG_BUCKETS}
    worker_active_counts: Dict[int, int] = {}
    seasonal_hotspots: Dict[str, Dict[str, Any]] = {
        "Winter": {"hotspot_count": 0, "ward_counts": {}},
        "Spring": {"hotspot_count": 0, "ward_counts": {}},
        "Summer": {"hotspot_count": 0, "ward_counts": {}},
        "Fall": {"hotspot_count": 0, "ward_counts": {}},
    }
    monthly_hotspots: Dict[int, int] = {month: 0 for month in range(1, 13)}

    ever_resolved_count = 0
    reopened_count = 0
    total_sla_candidates = 0
    sla_breaches = 0
    open_sla_breaches = 0
    closed_sla_breaches = 0
    active_assignments = 0

    for report in reports:
        status_value = (
            getattr(report.status, 'value', report.status) if isinstance(report.status, models.ReportStatus) else str(report.status or "")
        )
        created_at = _to_utc(report.created_at)
        resolved_at = _to_utc(report.resolved_at)
        ward_name = _resolve_report_ward(report, ward_cache)
        priority_key = _safe_priority_key(report.ai_priority)

        if created_at and resolved_at and resolved_at >= created_at:
            hours = max((resolved_at - created_at).total_seconds() / 3600.0, 0.0)
            ward_resolution_hours.setdefault(ward_name, []).append(hours)

        if status_value != models.ReportStatus.RESOLVED.value and created_at:
            age_days = max((now_utc - created_at).total_seconds() / 86400.0, 0.0)
            backlog_bucket = _bucketize_backlog_age(age_days)
            backlog_counts[backlog_bucket] += 1

        if resolved_at is not None:
            ever_resolved_count += 1
            if status_value != models.ReportStatus.RESOLVED.value:
                reopened_count += 1

        if created_at:
            total_sla_candidates += 1
            target_hours = SLA_HOURS_BY_PRIORITY.get(priority_key, SLA_HOURS_BY_PRIORITY[models.Priority.LOW.value])
            elapsed_hours = (
                max((resolved_at - created_at).total_seconds() / 3600.0, 0.0)
                if status_value == models.ReportStatus.RESOLVED.value and resolved_at
                else max((now_utc - created_at).total_seconds() / 3600.0, 0.0)
            )
            if elapsed_hours > target_hours:
                sla_breaches += 1
                if status_value == models.ReportStatus.RESOLVED.value:
                    closed_sla_breaches += 1
                else:
                    open_sla_breaches += 1

        is_hotspot = bool(report.hotspot_flag) or (
            priority_key == models.Priority.HIGH.value and (report.severity or 0) >= 7
        )
        if is_hotspot and created_at:
            season = _season_from_month(created_at.month)
            seasonal_hotspots[season]["hotspot_count"] += 1
            ward_counts = seasonal_hotspots[season]["ward_counts"]
            ward_counts[ward_name] = ward_counts.get(ward_name, 0) + 1
            monthly_hotspots[created_at.month] += 1

        if (
            report.assignment
            and report.assignment.worker_id is not None
            and status_value != models.ReportStatus.RESOLVED.value
        ):
            worker_id = int(report.assignment.worker_id)
            worker_active_counts[worker_id] = worker_active_counts.get(worker_id, 0) + 1
            active_assignments += 1

    median_resolution_by_ward = []
    for ward_name, hours_list in ward_resolution_hours.items():
        median_hours = _median_or_none(hours_list)
        if median_hours is None:
            continue
        median_resolution_by_ward.append(
            {
                "ward": ward_name,
                "median_resolution_hours": round(median_hours, 1),
                "resolved_count": len(hours_list),
            }
        )
    median_resolution_by_ward.sort(
        key=lambda row: (row["median_resolution_hours"], row["resolved_count"]),
        reverse=True,
    )

    backlog_total = sum(backlog_counts.values())
    backlog_aging_buckets = [
        {
            "bucket": label,
            "count": backlog_counts[label],
            "share": round(backlog_counts[label] / backlog_total, 3) if backlog_total else 0.0,
        }
        for label, _, _ in ANALYTICS_BACKLOG_BUCKETS
    ]

    worker_rows = []
    for worker in workers:
        active_tasks = worker_active_counts.get(worker.id, 0)
        worker_rows.append(
            {
                "worker_id": worker.id,
                "name": worker.name,
                "active_tasks": active_tasks,
                "utilization_rate": round(active_tasks / DEFAULT_WORKER_CAPACITY, 3),
            }
        )
    worker_rows.sort(key=lambda row: (row["active_tasks"], row["name"]), reverse=True)

    total_worker_capacity = len(workers) * DEFAULT_WORKER_CAPACITY
    global_utilization = (
        round(active_assignments / total_worker_capacity, 3)
        if total_worker_capacity > 0
        else 0.0
    )

    seasonal_hotspot_trends = []
    for season in ("Winter", "Spring", "Summer", "Fall"):
        season_info = seasonal_hotspots[season]
        top_wards = sorted(
            season_info["ward_counts"].items(),
            key=lambda item: item[1],
            reverse=True,
        )[:3]
        seasonal_hotspot_trends.append(
            {
                "season": season,
                "hotspot_count": season_info["hotspot_count"],
                "top_wards": [{"ward": ward, "count": count} for ward, count in top_wards],
            }
        )

    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_hotspot_trends = [
        {"month": month_labels[month - 1], "hotspot_count": monthly_hotspots[month]}
        for month in range(1, 13)
    ]

    return {
        "median_resolution_by_ward": median_resolution_by_ward[:12],
        "backlog_aging_buckets": backlog_aging_buckets,
        "reopen_rate": round(reopened_count / ever_resolved_count, 3) if ever_resolved_count else 0.0,
        "reopened_count": reopened_count,
        "ever_resolved_count": ever_resolved_count,
        "sla_breach_rate": round(sla_breaches / total_sla_candidates, 3) if total_sla_candidates else 0.0,
        "sla_breach_breakdown": {
            "total_candidates": total_sla_candidates,
            "breached": sla_breaches,
            "open_breaches": open_sla_breaches,
            "closed_breaches": closed_sla_breaches,
            "targets_hours": SLA_HOURS_BY_PRIORITY,
        },
        "worker_utilization": {
            "capacity_per_worker": DEFAULT_WORKER_CAPACITY,
            "active_assignments": active_assignments,
            "worker_count": len(workers),
            "engaged_workers": sum(1 for row in worker_rows if row["active_tasks"] > 0),
            "global_utilization_rate": global_utilization,
            "per_worker": worker_rows,
        },
        "seasonal_hotspot_trends": seasonal_hotspot_trends,
        "monthly_hotspot_trends": monthly_hotspot_trends,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/analytics")
def get_analytics(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")

    total = db.query(models.Report).count()

    unresolved = db.query(models.Report)\
        .filter(models.Report.status != models.ReportStatus.RESOLVED)\
        .count()

    resolved_reports = db.query(models.Report).filter(
        models.Report.status == models.ReportStatus.RESOLVED,
        models.Report.resolved_at.isnot(None)
    ).all()

    avg_hours = 0
    if resolved_reports:
        total_seconds = sum(
            (r.resolved_at - r.created_at).total_seconds()
            for r in resolved_reports
        )
        avg_hours = round((total_seconds / 3600) / len(resolved_reports), 1)

    avg_rating = db.query(func.avg(models.Report.satisfaction_rating)).scalar() or 0.0

    cat_counts = db.query(
        models.Report.category,
        func.count(models.Report.id)
    ).group_by(models.Report.category).all()

    cat_stats = {cat: count for cat, count in cat_counts}
    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment)
    ).all()
    workers = db.query(models.User).filter(
        models.User.role == models.UserRole.FIELD_WORKER
    ).all()
    complaint_records = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        complaint_records.append(_to_admin_complaint_record(report, analysis))
    strategic_intelligence = get_admin_insights(complaint_records)
    advanced_metrics = _compute_advanced_admin_analytics(reports, workers)

    # Calculate daily trends for the last 30 days
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)

    # SQLite-compatible date grouping
    # For SQLite, we use strftime('%Y-%m-%d', created_at) if it's stored as datetime string
    # Assuming SQLAlchemy handles this abstraction or we use func.date()

    daily_counts = db.query(
        func.date(models.Report.created_at).label('date'),
        func.count(models.Report.id).label('count')
    ).filter(
        models.Report.created_at >= thirty_days_ago
    ).group_by(
        func.date(models.Report.created_at)
    ).order_by(
        func.date(models.Report.created_at)
    ).all()

    # Format for frontend: labels (dates) and data (counts)
    # Ensure all days are represented (fill zeros)?
    # For simplicity, let's just send what we have, or better, fill gaps.

    # Create a dict for easy lookup
    counts_map = {str(d[0]): d[1] for d in daily_counts if d[0]}

    daily_trends = []
    for i in range(30):
        d = thirty_days_ago + timedelta(days=i)
        date_str = d.strftime("%Y-%m-%d")
        daily_trends.append({
            "date": date_str,
            "count": counts_map.get(date_str, 0)
        })

    return {
        "total": total,
        "unresolved": unresolved,
        "avg_time": avg_hours,
        "satisfaction": round(avg_rating, 1),
        "categories": cat_stats,
        "daily_trends": daily_trends,
        "strategic_intelligence": strategic_intelligence,
        "advanced_metrics": advanced_metrics,
    }


@router.get("/stats")
def get_dashboard_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")
    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment)
    ).all()
    workers = db.query(models.User).filter(
        models.User.role == models.UserRole.FIELD_WORKER
    ).all()
    complaint_records = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        complaint_records.append(_to_admin_complaint_record(report, analysis))
    strategic_intelligence = get_admin_insights(complaint_records)
    advanced_metrics = _compute_advanced_admin_analytics(reports, workers)

    return {
        "pending": db.query(models.Report).filter(models.Report.status == models.ReportStatus.PENDING).count(),
        "resolved": db.query(models.Report).filter(models.Report.status == models.ReportStatus.RESOLVED).count(),
        "high_priority": db.query(models.Report).filter(models.Report.ai_priority == models.Priority.HIGH).count(),
        "active_workers": len(workers),
        "municipality_risk_score": strategic_intelligence["municipality_risk_score"],
        "hotspot_zone_count": len(strategic_intelligence["hotspot_zones"]),
        "reopen_rate": advanced_metrics["reopen_rate"],
        "sla_breach_rate": advanced_metrics["sla_breach_rate"],
        "worker_utilization_rate": advanced_metrics["worker_utilization"]["global_utilization_rate"],
        "advanced_metrics": advanced_metrics,
    }


@router.get("/workers", response_model=List[UserOut])
def get_workers(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all users with the FieldWorker role"""
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")
    workers = db.query(models.User).filter(
        models.User.role == models.UserRole.FIELD_WORKER
    ).all()
    return workers


@router.get("/users", response_model=List[UserOut])
def get_all_users(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all users (Admin only)"""
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized")
    users = db.query(models.User).all()
    return users


@router.patch("/users/{user_id}/municipal-approval")
def update_municipal_admin_approval(
    user_id: int,
    request: MunicipalApprovalRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.role != models.UserRole.MUNICIPAL_ADMIN:
        raise HTTPException(status_code=400, detail="Target user is not a MunicipalAdmin")

    if request.action == MunicipalApprovalAction.APPROVE:
        user.approval_status = APPROVAL_APPROVED
    else:
        user.approval_status = APPROVAL_REJECTED

    db.commit()
    db.refresh(user)

    return {
        "status": "updated",
        "user_id": user.id,
        "approval_status": user.approval_status
    }


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent self-deletion if desired, or skip.
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own admin account")

    # Due to lack of cascade rules on some relationships, manually delete child records.
    # 1. Delete assignments assigned to this worker
    db.query(models.Assignment).filter(models.Assignment.worker_id == user_id).delete(synchronize_session=False)

    # 2. Delete report events where this user was the actor
    db.query(models.ReportEvent).filter(models.ReportEvent.actor_id == user_id).delete(synchronize_session=False)

    # 3. Delete messages involving this user
    db.query(models.Message).filter(or_(models.Message.sender_id == user_id, models.Message.recipient_id == user_id)).delete(synchronize_session=False)

    # 4. Handle reports created by the user
    user_reports = db.query(models.Report).filter(models.Report.user_id == user_id).all()
    for report in user_reports:
        # Before deleting report, delete its events and assignments
        db.query(models.ReportEvent).filter(models.ReportEvent.report_id == report.id).delete(synchronize_session=False)
        db.query(models.Assignment).filter(models.Assignment.report_id == report.id).delete(synchronize_session=False)
        db.delete(report)

    # 5. Delete the user
    db.delete(user)
    db.commit()

    return {"status": "deleted", "id": user_id}


@router.get("/workers/stats/me")
def get_worker_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get statistics for the logged-in field worker"""
    if current_user.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=403, detail="Not authorized")

    # 1. Total Assignments
    assignments_query = db.query(models.Assignment).filter(
        models.Assignment.worker_id == current_user.id
    )
    total_assignments = assignments_query.count()

    # 2. Resolved Assignments
    # Join Assignment -> Report to check status
    resolved_count = db.query(models.Assignment).join(models.Report).filter(
        models.Assignment.worker_id == current_user.id,
        models.Report.status == models.ReportStatus.RESOLVED
    ).count()

    # 3. Pending/In Progress
    pending_count = db.query(models.Assignment).join(models.Report).filter(
        models.Assignment.worker_id == current_user.id,
        models.Report.status.in_([
            models.ReportStatus.ASSIGNED,
            models.ReportStatus.IN_PROGRESS,
            models.ReportStatus.VERIFICATION_PENDING
        ])
    ).count()

    return {
        "total_assignments": total_assignments,
        "resolved_count": resolved_count,
        "pending_count": pending_count,
        "completion_rate": int((resolved_count / total_assignments * 100) if total_assignments > 0 else 0)
    }


@router.get("/users/stats/me")
async def get_user_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get statistics for the current user including reports submitted, resolved, etc."""

    # Total reports submitted by this user
    total_reports = db.query(models.Report).filter(
        models.Report.user_id == current_user.id
    ).count()

    # Reports resolved
    resolved_reports = db.query(models.Report).filter(
        models.Report.user_id == current_user.id,
        models.Report.status == models.ReportStatus.RESOLVED
    ).count()

    # Calculate success rate
    success_rate = round((resolved_reports / total_reports * 100), 0) if total_reports > 0 else 0

    # Calculate community points (example formula: 50 points per report, 100 bonus per resolved)
    community_points = (total_reports * 50) + (resolved_reports * 100)

    # Determine tier based on points
    if community_points >= 2000:
        tier = "Elite Citizen"
    elif community_points >= 1000:
        tier = "Gold Tier"
    elif community_points >= 500:
        tier = "Silver Tier"
    else:
        tier = "Bronze Tier"

    # Calculate progress to next rank
    next_tier_threshold = 1500 if tier == "Gold Tier" else 2000
    progress = min(round((community_points / next_tier_threshold) * 100, 0), 100)
    points_needed = max(next_tier_threshold - community_points, 0)

    # Get reports from this month
    today = date.today()
    first_day_of_month = today.replace(day=1)

    monthly_reports = db.query(models.Report).filter(
        models.Report.user_id == current_user.id,
        models.Report.created_at >= first_day_of_month
    ).count()

    return {
        "total_reports": total_reports,
        "resolved_reports": resolved_reports,
        "success_rate": int(success_rate),
        "community_points": community_points,
        "tier": tier,
        "progress_to_next_rank": int(progress),
        "points_needed": points_needed,
        "monthly_reports": monthly_reports
    }
