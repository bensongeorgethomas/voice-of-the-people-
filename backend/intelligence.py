# intelligence.py — All /intelligence routes and AI/chatbot helpers
# Extracted from main.py with zero logic changes.

import io
import traceback
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

import models
from deps import (
    APPROVAL_APPROVED,
    get_current_user,
    get_db,
    get_user_approval_status,
    is_admin_or_approved_municipal,
)
from municipal_locations import MUNICIPAL_LOCATIONS
from reports import (
    _get_or_build_analysis,
    _nearby_open_reports,
    _serialize_analysis,
    _deserialize_analysis,
    _compute_and_store_report_analysis,
)
from schemas import ChatbotReplyRequest, TTSRequest

from ai.civic_intelligence import (
    analyze_complaint,
    build_chatbot_role_context,
    get_admin_insights,
    get_chatbot_smalltalk_reply,
    get_citizen_feedback,
    get_municipal_action_view,
    get_worker_task_view,
    get_nearby_municipal_locations,
)

router = APIRouter(tags=["intelligence"])


# ---------------------------------------------------------------------------
# Sarvam AI client (Speech-to-Text / Text-to-Speech)
# ---------------------------------------------------------------------------

try:
    import sarvamai
    # The SDK automatically picks up SARVAM_API_KEY from the environment
    sarvam_client = sarvamai.SarvamAI()
except Exception as e:
    sarvam_client = None
    print(f"Warning: sarvamai SDK error or not installed. STT/TTS endpoints will fail. ({e})")


# ---------------------------------------------------------------------------
# Intelligence helper functions
# ---------------------------------------------------------------------------

def _to_admin_complaint_record(report: models.Report, analysis: Dict[str, Any]) -> Dict[str, Any]:
    from reports import _report_resolution_hours
    worker_id = report.assignment.worker_id if report.assignment else None
    return {
        "report_id": report.id,
        "zone": _build_zone_key(report.lat, report.long),
        "severity_score": float(analysis.get("severity_score", report.severity or 1)),
        "hotspot_flag": bool(analysis.get("hotspot_flag", report.hotspot_flag)),
        "is_spam": bool(analysis.get("is_spam", False)),
        "status": getattr(report.status, 'value', report.status) if report.status else None,
        "worker_id": worker_id,
        "resolution_time_hours": _report_resolution_hours(report),
    }


def _build_zone_key(lat: Optional[float], long: Optional[float]) -> str:
    if lat is None or long is None:
        return "Unknown"
    return f"{round(lat, 2)},{round(long, 2)}"


def _to_chatbot_complaint_record(report: models.Report, analysis: Dict[str, Any]) -> Dict[str, Any]:
    record = _to_admin_complaint_record(report, analysis)
    record.update(
        {
            "category": analysis.get("category", report.category),
            "priority": analysis.get("priority", getattr(report.ai_priority, 'value', report.ai_priority) if report.ai_priority else "Low"),
            "summary": analysis.get("summary", report.description),
        }
    )
    return record


def _fetch_workers_data(db: Session) -> List[Dict[str, Any]]:
    workers = db.query(models.User).filter(
        models.User.role == models.UserRole.FIELD_WORKER
    ).all()
    return [
        {
            "id": worker.id,
            "name": worker.name,
            "phone": worker.phone,
            "role": getattr(worker.role, 'value', worker.role),
        }
        for worker in workers
    ]


def _fetch_assignments_data(db: Session) -> List[Dict[str, Any]]:
    assignments = db.query(models.Assignment).options(
        joinedload(models.Assignment.report)
    ).all()
    rows: List[Dict[str, Any]] = []
    for assignment in assignments:
        report_status = (
            getattr(assignment.report.status, 'value', assignment.report.status)
            if assignment.report and assignment.report.status
            else None
        )
        rows.append(
            {
                "assignment_id": assignment.id,
                "worker_id": assignment.worker_id,
                "report_id": assignment.report_id,
                "report_status": report_status,
            }
        )
    return rows


def _fetch_worker_task_records(
    db: Session, worker_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    assignment_query = db.query(models.Assignment)
    if worker_id is not None:
        assignment_query = assignment_query.filter(models.Assignment.worker_id == worker_id)

    assignments = assignment_query.options(joinedload(models.Assignment.report)).all()
    report_ids = [assignment.report_id for assignment in assignments if assignment.report_id is not None]
    if not report_ids:
        return []

    reports = db.query(models.Report).filter(models.Report.id.in_(report_ids)).all()
    records: List[Dict[str, Any]] = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        worker_view = get_worker_task_view(analysis)
        records.append({
            "report_id": report.id,
            "category": report.category,
            "description": report.description,
            "status": report.status,
            "severity": report.severity,
            "priority": report.ai_priority,
            "created_at": report.created_at.isoformat() if report.created_at else None,
            "lat": report.lat,
            "long": report.long,
            "location": get_nearby_municipal_locations(report.lat, report.long, MUNICIPAL_LOCATIONS, limit=1)[0]["name"] if get_nearby_municipal_locations(report.lat, report.long, MUNICIPAL_LOCATIONS, limit=1) else "Unknown Location",
            **worker_view
        })
    return records


def _resolve_location_for_chatbot(
    db: Session,
    current_user: models.User,
    latitude: Optional[float],
    longitude: Optional[float],
) -> Tuple[Optional[float], Optional[float]]:
    if latitude is not None and longitude is not None:
        return latitude, longitude

    latest_report = db.query(models.Report).filter(
        models.Report.user_id == current_user.id
    ).order_by(models.Report.created_at.desc()).first()

    if latest_report and latest_report.lat is not None and latest_report.long is not None:
        return latest_report.lat, latest_report.long

    return latitude, longitude


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/intelligence/admin")
def get_admin_intelligence(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized")

    reports = db.query(models.Report).options(
        joinedload(models.Report.assignment)
    ).all()

    complaint_records = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        complaint_records.append(_to_admin_complaint_record(report, analysis))

    return get_admin_insights(complaint_records)


@router.get("/intelligence/municipal/feed")
def get_municipal_intelligence_feed(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")

    reports = db.query(models.Report).filter(
        models.Report.status.in_(
            [
                models.ReportStatus.PENDING,
                models.ReportStatus.ASSIGNED,
                models.ReportStatus.IN_PROGRESS,
                models.ReportStatus.VERIFICATION_PENDING,
            ]
        )
    ).order_by(models.Report.created_at.desc()).limit(100).all()

    rows = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        rows.append(
            {
                "report_id": report.id,
                "status": getattr(report.status, 'value', report.status),
                "created_at": report.created_at,
                "location": {"lat": report.lat, "long": report.long},
                "action_view": get_municipal_action_view(analysis),
            }
        )
    return rows


@router.get("/intelligence/municipal/reports/{report_id}")
def get_municipal_report_intelligence(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_admin_or_approved_municipal(current_user):
        raise HTTPException(status_code=403, detail="Not authorized")

    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    analysis = _get_or_build_analysis(db, report)
    return get_municipal_action_view(analysis)


@router.get("/intelligence/worker/tasks")
def get_worker_intelligence_tasks(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != models.UserRole.FIELD_WORKER:
        raise HTTPException(status_code=403, detail="Not authorized")

    assignments = db.query(models.Assignment).filter(
        models.Assignment.worker_id == current_user.id
    ).all()
    report_ids = [a.report_id for a in assignments]
    if not report_ids:
        return []

    reports = db.query(models.Report).filter(
        models.Report.id.in_(report_ids)
    ).order_by(models.Report.created_at.desc()).all()

    assignments_data = _fetch_assignments_data(db)
    tasks = []
    for report in reports:
        analysis = _get_or_build_analysis(db, report)
        # Updated call to match new signature in ai.civic_intelligence
        tasks.append({"report_id": report.id, **get_worker_task_view(analysis)})
    return tasks


@router.get("/intelligence/citizen/reports/{report_id}")
def get_citizen_report_intelligence(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if current_user.role != models.UserRole.ADMIN and report.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    analysis = _get_or_build_analysis(db, report)

    # Inline citizen feedback logic to avoid import/arg mismatch
    status_str = getattr(report.status, 'value', report.status) if hasattr(report.status, "value") else str(report.status)
    if status_str == "Resolved":
        return f"Your complaint (ID: {report.id}) has been resolved. Thank you for your patience!"
    elif status_str == "In Progress":
        return f"Your complaint (ID: {report.id}) is currently being worked on."
    elif status_str == "Assigned":
        return f"Your complaint (ID: {report.id}) has been assigned to a field worker."
    else:
        return f"Your complaint (ID: {report.id}) is pending review."


@router.get("/intelligence/chatbot/context")
def get_chatbot_context(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if (
            current_user.role == models.UserRole.MUNICIPAL_ADMIN
            and get_user_approval_status(current_user) != APPROVAL_APPROVED
        ):
            raise HTTPException(status_code=403, detail="Municipal admin account is not approved")

        reports = db.query(models.Report).options(
            joinedload(models.Report.assignment)
        ).all()

        complaints_data: List[Dict[str, Any]] = []
        for report in reports:
            analysis = _get_or_build_analysis(db, report)
            complaints_data.append(_to_chatbot_complaint_record(report, analysis))

        workers_data = _fetch_workers_data(db)
        assignments_data = _fetch_assignments_data(db)

        lat, lon = _resolve_location_for_chatbot(db, current_user, latitude, longitude)

        worker_tasks: List[Dict[str, Any]] = []
        if current_user.role == models.UserRole.FIELD_WORKER:
            worker_tasks = _fetch_worker_task_records(db, current_user.id)
        elif current_user.role == models.UserRole.ADMIN:
            worker_tasks = _fetch_worker_task_records(db)

        context = build_chatbot_role_context(
            role=getattr(current_user.role, 'value', current_user.role),
            complaints_data=complaints_data,
            workers_data=workers_data,
            assignments_data=assignments_data,
            municipal_locations=MUNICIPAL_LOCATIONS,
            latitude=lat,
            longitude=lon,
            worker_tasks=worker_tasks,
        )

        return context
    except Exception as e:
        print(f"ERROR in get_chatbot_context: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal Server Error loading chatbot context")


@router.post("/intelligence/chatbot/stt")
async def chatbot_stt(
    file: UploadFile = File(...),
    language_code: str = Form("en-IN"),
):
    if not sarvam_client:
        raise HTTPException(status_code=503, detail="Voice features are currently unavailable.")
    try:
        import os
        import tempfile

        audio_bytes = await file.read()

        # Save to a temp file so the SDK can read it properly
        ext = "webm"
        content_type = file.content_type or "audio/webm"
        if "mp4" in content_type:
            ext = "mp4"
        elif "wav" in content_type:
            ext = "wav"
        elif "ogg" in content_type:
            ext = "ogg"

        tmp_path = None
        try:
            # Write audio bytes to a temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            # Open the file for the SDK
            with open(tmp_path, "rb") as audio_file:
                response = sarvam_client.speech_to_text.transcribe(
                    file=audio_file,
                    language_code=language_code,
                    model="saaras:v3",
                )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

        transcript = getattr(response, "transcript", None) or ""
        print(f"STT OK: language={language_code}, transcript={transcript[:80]}")
        return {"transcript": transcript}
    except Exception as e:
        print(f"STT Error (language={language_code}):", traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"STT processing failed: {str(e)}")


@router.post("/intelligence/chatbot/tts")
async def chatbot_tts(payload: TTSRequest):
    if not sarvam_client:
        raise HTTPException(status_code=503, detail="Voice features are currently unavailable.")
    try:
        import base64

        response = sarvam_client.text_to_speech.convert(
            text=payload.text,
            target_language_code=payload.language_code,
            speaker="shubh",
            model="bulbul:v3"
        )
        audio_bytes = base64.b64decode(response.audios[0])
        return StreamingResponse(io.BytesIO(audio_bytes), media_type="audio/wav")
    except Exception as e:
        print("TTS Error:", traceback.format_exc())
        raise HTTPException(status_code=500, detail="TTS processing failed")


@router.post("/intelligence/chatbot/reply")
def get_chatbot_reply(
    payload: ChatbotReplyRequest,
    current_user: models.User = Depends(get_current_user),
):
    role = payload.role or getattr(current_user, "role", "Citizen")
    reply = get_chatbot_smalltalk_reply(
        payload.message,
        str(role),
        language_code=payload.language_code,
        language_name=payload.language_name,
    )
    return {"reply": reply}
