# reports.py — All /reports routes and shared report helpers
# Extracted from main.py with zero logic changes.
#
# NOTE FOR OTHER MODULES: The helper functions (_get_or_build_analysis,
# _append_report_event, _serialize_analysis, etc.) are also imported by
# intelligence.py, analytics.py, and vision.py — import them from here.

import json
import os
import shutil
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

import models
from deps import (
    APPROVAL_APPROVED,
    get_current_user,
    get_db,
    is_admin_or_approved_municipal,
)
from municipal_locations import MUNICIPAL_LOCATIONS
from schemas import (
    AssignmentRequest,
    ReportEventOut,
    ReportOut,
    UpdateStatusSchema,
    VerificationAction,
    VerificationSchema,
)

from ai.civic_intelligence import (
    analyze_complaint,
    get_nearby_municipal_locations,
)

router = APIRouter(tags=["reports"])


# ---------------------------------------------------------------------------
# Shared constants
# ---------------------------------------------------------------------------

NEARBY_DELTA = 0.01


# ---------------------------------------------------------------------------
# Shared helper functions (also imported by intelligence.py, analytics.py,
# vision.py)
# ---------------------------------------------------------------------------

def _priority_to_enum(priority: str) -> models.Priority:
    if priority == "Critical":
        return models.Priority.HIGH
    if priority == models.Priority.HIGH.value:
        return models.Priority.HIGH
    if priority == models.Priority.MEDIUM.value:
        return models.Priority.MEDIUM
    return models.Priority.LOW


def _build_zone_key(lat: Optional[float], long: Optional[float]) -> str:
    if lat is None or long is None:
        return "Unknown"
    return f"{round(lat, 2)},{round(long, 2)}"


def _nearby_open_reports(
    db: Session,
    lat: float,
    long: float,
    exclude_report_id: Optional[int] = None,
) -> List[models.Report]:
    reports = db.query(models.Report).filter(
        models.Report.status != models.ReportStatus.RESOLVED
    ).all()
    nearby: List[models.Report] = []
    for report in reports:
        if exclude_report_id is not None and report.id == exclude_report_id:
            continue
        if report.lat is None or report.long is None:
            continue
        if abs(report.lat - lat) <= NEARBY_DELTA and abs(report.long - long) <= NEARBY_DELTA:
            nearby.append(report)
    return nearby


def _serialize_analysis(analysis: Dict[str, Any]) -> str:
    return json.dumps(analysis, ensure_ascii=True, separators=(",", ":"))


def _deserialize_analysis(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _status_to_value(value: Optional[Any]) -> Optional[str]:
    if value is None:
        return None
    return value.value if hasattr(value, "value") else str(value)


def _serialize_event_details(details: Optional[Dict[str, Any]]) -> Optional[str]:
    if details is None:
        return None
    if not isinstance(details, dict):
        details = {"value": details}
    return json.dumps(details, ensure_ascii=True, separators=(",", ":"))


def _deserialize_event_details(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _append_report_event(
    db: Session,
    report_id: int,
    event_type: str,
    event_action: str,
    actor: Optional[models.User] = None,
    from_status: Optional[str] = None,
    to_status: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> models.ReportEvent:
    event = models.ReportEvent(
        report_id=report_id,
        event_type=event_type,
        event_action=event_action,
        actor_id=actor.id if actor else None,
        actor_role=getattr(actor.role, 'value', actor.role) if actor and getattr(actor, "role", None) else None,
        actor_name=actor.name if actor else None,
        actor_email=actor.email if actor else None,
        from_status=from_status,
        to_status=to_status,
        details=_serialize_event_details(details),
    )
    db.add(event)
    return event


def _serialize_report_event(event: models.ReportEvent) -> ReportEventOut:
    return ReportEventOut(
        id=event.id,
        report_id=event.report_id,
        event_type=event.event_type,
        event_action=event.event_action,
        actor_id=event.actor_id,
        actor_role=event.actor_role,
        actor_name=event.actor_name,
        actor_email=event.actor_email,
        from_status=event.from_status,
        to_status=event.to_status,
        details=_deserialize_event_details(event.details),
        created_at=event.created_at,
    )


def _assert_can_view_report(
    report: models.Report,
    current_user: models.User,
    db: Session,
) -> None:
    if current_user.role == models.UserRole.ADMIN or is_admin_or_approved_municipal(current_user):
        return
    if current_user.role == models.UserRole.FIELD_WORKER:
        assignment = db.query(models.Assignment).filter(
            models.Assignment.report_id == report.id,
            models.Assignment.worker_id == current_user.id
        ).first()
        if assignment:
            return
        raise HTTPException(status_code=403, detail="Not assigned to this report")
    if report.user_id == current_user.id:
        return
    raise HTTPException(status_code=403, detail="Not authorized")


def _report_text_for_analysis(report: models.Report) -> str:
    category = (report.category or "").strip()
    description = (report.description or "").strip()
    if category and description:
        return f"{category}. {description}"
    return description or category


def _compute_and_store_report_analysis(db: Session, report: models.Report) -> Dict[str, Any]:
    nearby = _nearby_open_reports(db, report.lat, report.long, exclude_report_id=report.id)
    existing = [r.description for r in nearby if r.description]
    analysis = analyze_complaint(
        text=_report_text_for_analysis(report),
        latitude=report.lat,
        longitude=report.long,
        nearby_complaints_count=len(nearby),
        existing_complaints=existing,
    )
    report.ai_analysis = _serialize_analysis(analysis)
    report.hotspot_flag = bool(analysis.get("hotspot_flag", False))
    report.ai_priority = _priority_to_enum(str(analysis.get("priority", models.Priority.LOW.value)))
    report.severity = int(round(float(analysis.get("severity_score", report.severity or 1))))
    report.category = str(analysis.get("category") or report.category or "General")
    return analysis


def _get_or_build_analysis(db: Session, report: models.Report) -> Dict[str, Any]:
    parsed = _deserialize_analysis(report.ai_analysis)
    if parsed:
        return parsed
    analysis = _compute_and_store_report_analysis(db, report)
    db.commit()
    db.refresh(report)
    return analysis


def _report_resolution_hours(report: models.Report) -> Optional[float]:
    if not report.resolved_at:
        return None
    created = report.created_at or datetime.utcnow()
    return max((report.resolved_at - created).total_seconds() / 3600, 0.0)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/reports")
async def create_report(
    category: str = Form(...),
    description: str = Form(...),
    severity: int = Form(...),
    lat: float = Form(...),
    long: float = Form(...),
    image: Optional[UploadFile] = File(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print(f"DEBUG: create_report called. User: {current_user.email}")
    print(f"DEBUG: Data received - Category: {category}, Desc: {description}, Lat: {lat}, Long: {long}")
    print(f"DEBUG: Image received: {image}")
    if image:
        print(f"DEBUG: Image filename: {image.filename}, Content-Type: {image.content_type}")

    combined_text = f"{category}. {description}".strip()
    nearby_reports = _nearby_open_reports(db, lat, long)
    analysis = analyze_complaint(
        text=combined_text,
        latitude=lat,
        longitude=long,
        nearby_complaints_count=len(nearby_reports),
        existing_complaints=[r.description for r in nearby_reports if r.description],
    )

    priority_enum = _priority_to_enum(analysis["priority"])
    severity_score = max(1, min(10, int(round(float(analysis["severity_score"])))))
    final_category = analysis["category"] if analysis["category"] != "General" else category

    image_path = None
    if image:
        try:
            os.makedirs("uploads", exist_ok=True)
            image_path = f"uploads/{datetime.now().timestamp()}_{image.filename}"
            print(f"DEBUG: Saving image to {image_path}")

            with open(image_path, "wb") as buffer:
                shutil.copyfileobj(image.file, buffer)
            print("DEBUG: Image saved successfully")
        except Exception as e:
            print(f"DEBUG: Error saving image: {e}")
            raise HTTPException(status_code=500, detail=f"Image save failed: {str(e)}")

    try:
        print("DEBUG: Creating Report object")
        new_report = models.Report(
            user_id=current_user.id,
            category=final_category,
            description=description,
            lat=lat,
            long=long,
            status=models.ReportStatus.PENDING,
            severity=severity_score,
            ai_priority=priority_enum,
            image_url=image_path,
            ai_analysis=_serialize_analysis(analysis),
            hotspot_flag=bool(analysis["hotspot_flag"]),
        )
        print("DEBUG: Report object created. Adding to DB...")

        db.add(new_report)
        db.flush()
        _append_report_event(
            db,
            report_id=new_report.id,
            event_type="status_change",
            event_action="report_submitted",
            actor=current_user,
            from_status=None,
            to_status=models.ReportStatus.PENDING.value,
            details={
                "category": final_category,
                "severity": severity_score,
                "has_image": bool(image_path),
            },
        )
        _append_report_event(
            db,
            report_id=new_report.id,
            event_type="ai_action",
            event_action="initial_triage",
            actor=current_user,
            details={
                "priority": priority_enum.value,
                "severity_score": severity_score,
                "hotspot_flag": bool(analysis.get("hotspot_flag", False)),
                "nearby_open_reports_count": len(nearby_reports),
            },
        )
        print("DEBUG: Added to session. Committing...")
        db.commit()
        print("DEBUG: Committed. Refreshing...")
        db.refresh(new_report)
        print(f"DEBUG: Report created with ID: {new_report.id}")

        return {
            "status": "Report created",
            "id": new_report.id,
            "priority": priority_enum.value,
            "citizen_feedback": f"Your complaint (ID: {new_report.id}) has been submitted and is pending review.",
        }
    except Exception as e:
        print(f"DEBUG: Error creating report in DB: {e}")
        traceback.print_exc()
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get("/reports/{report_id}", response_model=ReportOut)
def get_report(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a single report by ID"""
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    _assert_can_view_report(report, current_user, db)

    data = ReportOut.model_validate(report)

    # Add assignment details if present
    if report.assignment:
        data.assigned_worker = report.assignment.worker.name
        data.assigned_at = report.assignment.assigned_at

    # Add user email if allowed
    if report.user:
        data.user_email = report.user.email

    # Add location name if possible
    if report.lat and report.long:
        nearby = get_nearby_municipal_locations(report.lat, report.long, MUNICIPAL_LOCATIONS, limit=1)
        if nearby:
            data.location = nearby[0]["name"]
        else:
            data.location = "Unknown Location"

    return data


@router.get("/reports/{report_id}/events", response_model=List[ReportEventOut])
def get_report_events(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    _assert_can_view_report(report, current_user, db)

    events = db.query(models.ReportEvent).filter(
        models.ReportEvent.report_id == report_id
    ).order_by(models.ReportEvent.created_at.asc(), models.ReportEvent.id.asc()).all()
    return [_serialize_report_event(event) for event in events]


@router.post("/analyze-image")
def analyze_report_image(image: UploadFile = File(...)):
    if not image.content_type or not image.content_type.startswith("image/"):
        return {
            "valid": False,
            "reason": "Only image files are accepted.",
            "confidence": 1.0,
            "tags": [],
            "issue_type": None,
        }

    image.file.seek(0, os.SEEK_END)
    size_bytes = image.file.tell()
    image.file.seek(0)

    max_size = 8 * 1024 * 1024
    if size_bytes > max_size:
        return {
            "valid": False,
            "reason": "Image exceeds 8 MB upload limit.",
            "confidence": 1.0,
            "tags": [],
            "issue_type": None,
        }

    return {
        "valid": True,
        "reason": "Image accepted for complaint evidence.",
        "confidence": 1.0,
        "tags": ["image_attached"],
        "issue_type": None,
    }


@router.patch("/reports/{report_id}/status")
def update_report_status(
    report_id: int,
    status_update: UpdateStatusSchema,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update report status (Field Worker only)"""
    if current_user.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=403, detail="Not authorized")

    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Verify assignment
    assignment = db.query(models.Assignment).filter(
        models.Assignment.report_id == report_id,
        models.Assignment.worker_id == current_user.id
    ).first()

    if not assignment:
        raise HTTPException(status_code=403, detail="Not assigned to this report")

    # Update Status
    try:
        new_status = models.ReportStatus(status_update.status)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid status")

    previous_status = _status_to_value(report.status)
    report.status = new_status

    if new_status == models.ReportStatus.RESOLVED:
        report.resolved_at = datetime.utcnow()

    _append_report_event(
        db,
        report_id=report.id,
        event_type="status_change",
        event_action="worker_status_update",
        actor=current_user,
        from_status=previous_status,
        to_status=new_status.value,
        details={"updated_by": "field_worker"},
    )

    db.commit()
    return {"status": "Updated", "new_status": new_status.value}


@router.post("/reports/{report_id}/proof")
def upload_resolution_proof(
    report_id: int,
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload proof of resolution image"""
    if current_user.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=403, detail="Not authorized")

    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Verify assignment
    assignment = db.query(models.Assignment).filter(
        models.Assignment.report_id == report_id,
        models.Assignment.worker_id == current_user.id
    ).first()

    if not assignment:
        raise HTTPException(status_code=403, detail="Not assigned to this report")

    # Save File (Append 'proof_' prefix)
    os.makedirs("uploads", exist_ok=True)
    file_path = f"uploads/proof_{report_id}_{int(datetime.now().timestamp())}_{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    previous_status = _status_to_value(report.status)
    report.resolution_image_url = file_path
    # CHANGED: Now sets to VERIFICATION_PENDING instead of RESOLVED
    report.status = models.ReportStatus.VERIFICATION_PENDING

    _append_report_event(
        db,
        report_id=report.id,
        event_type="proof_upload",
        event_action="resolution_proof_uploaded",
        actor=current_user,
        details={
            "file_path": file_path,
            "filename": file.filename,
        },
    )
    _append_report_event(
        db,
        report_id=report.id,
        event_type="status_change",
        event_action="awaiting_verification",
        actor=current_user,
        from_status=previous_status,
        to_status=models.ReportStatus.VERIFICATION_PENDING.value,
        details={"source": "proof_upload"},
    )

    db.commit()

    return {"status": "Proof uploaded, Verification Pending", "url": file_path}


@router.post("/reports/{report_id}/verify")
def verify_report(
    report_id: int,
    verification: VerificationSchema,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Citizen confirms or rejects the fix"""
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Optional: Check if current_user is the one who reported it
    if report.user_id != current_user.id and current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only the reporter can verify this issue")

    previous_status = _status_to_value(report.status)

    if verification.action == VerificationAction.CONFIRM:
        report.status = models.ReportStatus.RESOLVED
        report.resolved_at = datetime.utcnow()
        if verification.rating:
            report.satisfaction_rating = verification.rating

        _append_report_event(
            db,
            report_id=report.id,
            event_type="verification",
            event_action="verification_confirmed",
            actor=current_user,
            details={
                "rating": verification.rating,
            },
        )
        _append_report_event(
            db,
            report_id=report.id,
            event_type="status_change",
            event_action="verification_confirmed",
            actor=current_user,
            from_status=previous_status,
            to_status=models.ReportStatus.RESOLVED.value,
            details={"source": "citizen_verification"},
        )

    elif verification.action == VerificationAction.REJECT:
        # Re-open the issue
        report.status = models.ReportStatus.PENDING
        report.ai_priority = models.Priority.HIGH
        report.severity = max(report.severity or 1, 8)
        analysis = _deserialize_analysis(report.ai_analysis)
        if not analysis:
            analysis = _compute_and_store_report_analysis(db, report)
        analysis["priority"] = models.Priority.HIGH.value
        analysis["severity_score"] = max(float(analysis.get("severity_score", 1.0)), 8.0)
        report.ai_analysis = _serialize_analysis(analysis)
        # We might want to clear assignment or keep it assigned for rework
        # Let's keep assignment but maybe notify logic (out of scope)
        # report.description += f"\n[REOPENED: {verification.reason}]" # Optional logging

        _append_report_event(
            db,
            report_id=report.id,
            event_type="verification",
            event_action="verification_rejected",
            actor=current_user,
            details={
                "reason": verification.reason,
                "rating": verification.rating,
            },
        )
        _append_report_event(
            db,
            report_id=report.id,
            event_type="status_change",
            event_action="verification_rejected",
            actor=current_user,
            from_status=previous_status,
            to_status=models.ReportStatus.PENDING.value,
            details={"source": "citizen_verification"},
        )
        _append_report_event(
            db,
            report_id=report.id,
            event_type="ai_action",
            event_action="reopened_priority_escalation",
            actor=current_user,
            details={
                "priority": getattr(report.ai_priority, 'value', report.ai_priority) if report.ai_priority else None,
                "severity": report.severity,
                "reason": verification.reason,
            },
        )

    db.commit()
    return {"status": "Verification processed", "new_status": getattr(report.status, 'value', report.status)}


@router.get("/reports/me", response_model=List[ReportOut])
def get_my_reports(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get reports created by the current user"""
    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment).joinedload(models.Assignment.worker),
        joinedload(models.Report.user)
    ).filter(models.Report.user_id == current_user.id).order_by(models.Report.created_at.desc()).all()

    results = []
    for r in reports:
        worker_name = r.assignment.worker.name if r.assignment and r.assignment.worker else "Unassigned"
        data = ReportOut.model_validate(r)
        data.assigned_worker = worker_name
        data.assigned_at = r.assignment.assigned_at if r.assignment else None
        data.user_email = r.user.email if r.user else "Anonymous"
        results.append(data)

    return results


@router.get("/reports", response_model=List[ReportOut])
def read_reports(db: Session = Depends(get_db)):
    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment).joinedload(models.Assignment.worker),
        joinedload(models.Report.user)
    ).all()

    results = []
    for r in reports:
        worker_name = r.assignment.worker.name if r.assignment and r.assignment.worker else "Unassigned"
        data = ReportOut.model_validate(r)
        data.assigned_worker = worker_name
        data.assigned_at = r.assignment.assigned_at if r.assignment else None
        data.user_email = r.user.email if r.user else "Anonymous"
        results.append(data)

    return results


@router.delete("/reports/{report_id}")
def delete_report(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a report (Municipal Admin / Admin only)"""
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")

    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    db.query(models.ReportEvent).filter(models.ReportEvent.report_id == report_id).delete()
    db.query(models.Assignment).filter(models.Assignment.report_id == report_id).delete()
    db.delete(report)
    db.commit()
    return {"status": "deleted"}


@router.get("/reports/priority", response_model=List[ReportOut])
def get_priority_reports(db: Session = Depends(get_db)):
    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment).joinedload(models.Assignment.worker)
    ).filter(
        models.Report.ai_priority == models.Priority.HIGH,
        models.Report.status == models.ReportStatus.PENDING
    ).order_by(models.Report.id.desc()).limit(5).all()

    results = []
    for r in reports:
        worker_name = r.assignment.worker.name if r.assignment and r.assignment.worker else "Unassigned"
        report_data = ReportOut.model_validate(r)
        report_data.assigned_worker = worker_name
        report_data.assigned_at = r.assignment.assigned_at if r.assignment else None
        results.append(report_data)

    return results


@router.post("/reports/{report_id}/assign")
def assign_report(
    report_id: int,
    request: AssignmentRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")

    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    worker = db.query(models.User).filter(models.User.id == request.worker_id).first()
    if not worker or worker.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=400, detail="Invalid worker")

    # Check if already assigned
    previous_status = _status_to_value(report.status)
    existing = db.query(models.Assignment).filter(models.Assignment.report_id == report_id).first()
    previous_worker_id = existing.worker_id if existing else None
    previous_worker_name = existing.worker.name if existing and existing.worker else None
    if existing:
        existing.worker_id = worker.id
    else:
        assignment = models.Assignment(report_id=report_id, worker_id=worker.id)
        db.add(assignment)

    report.status = models.ReportStatus.ASSIGNED

    _append_report_event(
        db,
        report_id=report.id,
        event_type="assignment",
        event_action="reassigned" if previous_worker_id else "assigned",
        actor=current_user,
        details={
            "worker_id": worker.id,
            "worker_name": worker.name,
            "previous_worker_id": previous_worker_id,
            "previous_worker_name": previous_worker_name,
        },
    )
    _append_report_event(
        db,
        report_id=report.id,
        event_type="status_change",
        event_action="assigned_to_worker",
        actor=current_user,
        from_status=previous_status,
        to_status=models.ReportStatus.ASSIGNED.value,
        details={"worker_id": worker.id},
    )

    db.commit()

    return {"status": "Assigned"}


@router.get("/reports/assigned/me", response_model=List[ReportOut])
def get_my_assignments(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=403, detail="Not authorized")

    assignments = db.query(models.Assignment).filter(models.Assignment.worker_id == current_user.id).all()
    report_ids = [a.report_id for a in assignments]

    reports = db.query(models.Report).filter(models.Report.id.in_(report_ids)).all()
    assignment_by_report_id = {a.report_id: a for a in assignments if a.report_id is not None}
    reports.sort(
        key=lambda r: (
            r.ai_priority != models.Priority.HIGH,
            -(r.severity or 0),
            r.created_at,
        )
    )

    results = []
    for r in reports:
        data = ReportOut.model_validate(r)
        data.assigned_worker = current_user.name
        assignment = assignment_by_report_id.get(r.id)
        data.assigned_at = assignment.assigned_at if assignment else None

        # Add location
        nearby = get_nearby_municipal_locations(r.lat, r.long, MUNICIPAL_LOCATIONS, limit=1)
        data.location = nearby[0]["name"] if nearby else "Unknown Location"

        results.append(data)

    return results


@router.get("/reports/user/recent")
async def get_user_recent_activity(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 5
):
    """Get recent activity for the current user"""

    reports = db.query(models.Report).filter(
        models.Report.user_id == current_user.id
    ).order_by(models.Report.created_at.desc()).limit(limit).all()

    activities = []
    for report in reports:
        # Calculate days ago
        days_ago = (datetime.now(timezone.utc) - report.created_at.replace(tzinfo=timezone.utc)).days

        if days_ago == 0:
            time_ago = "Today"
        elif days_ago == 1:
            time_ago = "1 day ago"
        else:
            time_ago = f"{days_ago} days ago"

        activity = {
            "id": report.id,
            "status": getattr(report.status, 'value', report.status),
            "category": report.category,
            "time_ago": time_ago,
            "is_resolved": report.status == models.ReportStatus.RESOLVED
        }
        activities.append(activity)

    return activities
