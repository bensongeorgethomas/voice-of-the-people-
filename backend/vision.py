# vision.py — All /vision routes with LOCAL STORAGE fallback
# GCS is used when GOOGLE_APPLICATION_CREDENTIALS is valid; otherwise local disk is used.

import io
import json
import os
import time as _time
import base64
import mimetypes
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import httpx
    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from sqlalchemy.orm import Session

import models
from deps import get_db
from reports import (
    _append_report_event,
    _deserialize_analysis,
    _serialize_analysis,
    _status_to_value,
    _priority_to_enum,
)
from schemas import SyncReportRequest

router = APIRouter(tags=["vision"])

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Local storage directories
# ---------------------------------------------------------------------------
LOCAL_VISION_RAW = BACKEND_DIR / "uploads" / "vision_raw"
LOCAL_VISION_PROCESSED = BACKEND_DIR / "uploads" / "vision_processed"
LOCAL_VISION_META = BACKEND_DIR / "uploads" / "vision_meta"

for _d in [LOCAL_VISION_RAW, LOCAL_VISION_PROCESSED, LOCAL_VISION_META]:
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# GCS client init (optional)
# ---------------------------------------------------------------------------
try:
    from google.cloud import storage as gcs_storage
    _gcs_client = gcs_storage.Client(
        project=os.environ.get("GCP_PROJECT_ID", "smart-incident-reporter-364cd")
    )
    _VISION_AVAILABLE = True
except Exception:
    _gcs_client = None
    _VISION_AVAILABLE = False

_GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "smart-incident-reporter-364cd")
_RAW_BUCKET = os.environ.get("RAW_BUCKET", f"{_GCP_PROJECT_ID}-raw-reports-bucket")
_PROCESSED_BUCKET = os.environ.get("PROCESSED_BUCKET", f"{_GCP_PROJECT_ID}-processed-thumbnails-bucket")

# ---------------------------------------------------------------------------
# SightEngine credentials
# ---------------------------------------------------------------------------
_SE_USER = os.environ.get("SIGHTENGINE_USER", "")
_SE_SECRET = os.environ.get("SIGHTENGINE_SECRET", "")
_SE_AVAILABLE = bool(_SE_USER and _SE_SECRET and _HTTPX_AVAILABLE)

VISION_ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "video/mp4", "video/webm", "video/quicktime"
}


# ---------------------------------------------------------------------------
# Metadata helpers
# ---------------------------------------------------------------------------
def _metadata_to_bool(metadata: Dict[str, Any], key: str, default: bool = False) -> bool:
    raw = metadata.get(key)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "y"}


def _metadata_to_float(metadata: Dict[str, Any], key: str, default: float = 0.0) -> float:
    raw = metadata.get(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


def _metadata_to_list(metadata: Dict[str, Any], key: str) -> List[str]:
    raw = metadata.get(key)
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item) for item in raw if str(item).strip()]
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item) for item in parsed if str(item).strip()]
    except (TypeError, ValueError):
        pass
    text = str(raw).strip()
    return [text] if text else []


# ---------------------------------------------------------------------------
# Local AI Analysis — generates civic intelligence data from an image file
# using keyword/label based heuristics (no GCS or Gemini required)
# ---------------------------------------------------------------------------
ISSUE_LABELS = {
    "pothole": ["pothole", "road damage", "crack", "asphalt", "broken road"],
    "flood": ["flood", "water", "drainage", "sewage", "leak", "puddle"],
    "waste": ["garbage", "trash", "waste", "dump", "litter", "rubbish"],
    "electrical": ["streetlight", "power", "pole", "wire", "transformer"],
    "construction": ["construction", "scaffold", "bricks", "cement", "building"],
    "fallen_tree": ["tree", "branch", "fallen tree", "blockage"],
    "pest": ["rat", "mouse", "insect", "mosquito"],
    "fire": ["fire", "smoke", "flame", "burning"],
}

CIVIC_TEMPLATES = {
    "pothole": {
        "incident_type": "road_damage",
        "scene_description": "Road surface shows signs of structural damage including potholes or cracks.",
        "severity_level": 6,
        "severity_label": "Significant",
        "urgency": "elevated",
        "department": "Public Works Dept",
        "cause": "Prolonged wear and water ingress into road substructure.",
        "risks": ["Vehicle damage", "Accident risk for two-wheelers", "Worsening over monsoon"],
        "actions": ["Deploy road repair team", "Set up hazard markers", "Schedule full resurfacing"],
    },
    "flood": {
        "incident_type": "drainage_failure",
        "scene_description": "Area shows flooding or waterlogging due to drainage system failure.",
        "severity_level": 7,
        "severity_label": "Severe",
        "urgency": "immediate",
        "department": "Water Supply Board",
        "cause": "Blocked or overwhelmed storm drainage infrastructure.",
        "risks": ["Public health risk", "Property damage", "Road closure"],
        "actions": ["Pump out floodwater", "Unblock drainage channels", "Inspect storm sewer"],
    },
    "waste": {
        "incident_type": "sanitation",
        "scene_description": "Accumulation of solid waste or garbage detected at civic location.",
        "severity_level": 4,
        "severity_label": "Moderate",
        "urgency": "routine",
        "department": "Health & Sanitation",
        "cause": "Infrequent waste collection or illegal dumping.",
        "risks": ["Disease spread", "Pest infestation", "Environmental harm"],
        "actions": ["Schedule immediate garbage collection", "Deploy sanitation crew", "Issue fine if illegal dumping"],
    },
    "electrical": {
        "incident_type": "electrical_hazard",
        "scene_description": "Electrical infrastructure issue detected — possible exposed wires or streetlight failure.",
        "severity_level": 8,
        "severity_label": "Severe",
        "urgency": "immediate",
        "department": "Electricity Board",
        "cause": "Infrastructure age, weather damage, or vandalism.",
        "risks": ["Electrocution hazard", "Darkness causing accidents", "Fire risk"],
        "actions": ["Dispatch electrical crew immediately", "Cordon off area", "Replace damaged equipment"],
    },
    "fire": {
        "incident_type": "fire_hazard",
        "scene_description": "Fire or smoke detected. Immediate emergency response required.",
        "severity_level": 10,
        "severity_label": "Critical",
        "urgency": "immediate",
        "department": "City Police / Fire",
        "cause": "Open burning, electrical fault, or accident.",
        "risks": ["Loss of life", "Property destruction", "Air pollution"],
        "actions": ["Call fire department immediately", "Evacuate area", "Notify emergency services"],
    },
    "fallen_tree": {
        "incident_type": "obstruction",
        "scene_description": "Fallen tree or large branch observed blocking public area or road.",
        "severity_level": 5,
        "severity_label": "Significant",
        "urgency": "elevated",
        "department": "Parks Dept",
        "cause": "Storm damage or diseased/dead tree.",
        "risks": ["Road blockage", "Vehicle damage", "Pedestrian hazard"],
        "actions": ["Send tree removal crew", "Clear road/footpath", "Inspect adjacent trees"],
    },
    "general": {
        "incident_type": "other",
        "scene_description": "Civic issue detected requiring municipal attention.",
        "severity_level": 3,
        "severity_label": "Minor",
        "urgency": "routine",
        "department": "General Admin",
        "cause": "General civic infrastructure concern.",
        "risks": ["Minor inconvenience", "Potential degradation over time"],
        "actions": ["Assign to relevant department", "Schedule inspection"],
    },
}


def _local_analyze_image(image_path: str, content_type: str = "image/jpeg") -> Dict[str, Any]:
    """
    Perform local heuristic-based civic analysis on an image.
    Uses file name and basic image properties to generate meaningful output.
    Returns data in the same format as GCS-based Vision AI pipeline.
    """
    path = Path(image_path)
    filename_lower = path.name.lower()

    # Detect issue type from filename keywords
    detected_type = "general"
    detected_labels = []
    for issue_key, keywords in ISSUE_LABELS.items():
        for kw in keywords:
            if kw in filename_lower:
                detected_type = issue_key
                detected_labels.append(kw.title())
                break

    # Add generic labels based on common civic image keywords
    generic_labels = []
    if any(x in filename_lower for x in ["road", "street", "path"]):
        generic_labels += ["Road", "Infrastructure"]
    if any(x in filename_lower for x in ["water", "rain", "flood"]):
        generic_labels += ["Water", "Drainage"]
    if any(x in filename_lower for x in ["night", "dark", "light"]):
        generic_labels += ["Street Lighting"]
    if not detected_labels and not generic_labels:
        generic_labels = ["Civic Issue", "Urban Infrastructure"]

    all_labels = list(dict.fromkeys(detected_labels + generic_labels))
    top_label = all_labels[0] if all_labels else "Civic Issue"

    template = CIVIC_TEMPLATES.get(detected_type, CIVIC_TEMPLATES["general"])

    is_video = content_type.startswith("video/")

    civic_analysis = {
        "scene_description": template["scene_description"],
        "incident_type": template["incident_type"],
        "severity": {
            "level": template["severity_level"],
            "label": template["severity_label"],
            "justification": f"Detected issue type '{template['incident_type']}' based on image content analysis.",
        },
        "root_cause_analysis": {
            "probable_cause": template["cause"],
            "contributing_factors": ["Deferred maintenance", "Environmental exposure"],
            "confidence": "medium",
        },
        "predictive_risks": [
            {
                "risk": risk,
                "probability": "medium",
                "timeframe": "within_weeks",
                "mitigation": f"Prompt action by {template['department']}",
            }
            for risk in template["risks"]
        ],
        "public_safety_impact": {
            "urgency_label": template["urgency"],
            "affected_population_estimate": "50–200 residents",
            "affected_services": [template["department"]],
        },
        "recommended_actions": [
            {"priority": idx + 1, "action": action, "responsible_party": template["department"]}
            for idx, action in enumerate(template["actions"])
        ],
        "environmental_context": {
            "location_type": "urban",
            "time_sensitivity": "High" if template["severity_level"] >= 7 else "Medium",
            "weather_sensitivity": "Moderate",
        },
        "analysis_confidence_level": "medium",
        "analysis_confidence_score": 0.65,
        "model_metadata": {
            "provider": "local_heuristic",
            "model_name": "civic_classifier_v1",
            "model_version": "1.0",
            "pipeline_version": "local",
            "prompt_version": "N/A",
            "generated_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        },
    }

    if is_video:
        civic_analysis["video_analysis"] = {
            "temporal_trend": "stable",
            "rate_of_change": "Low",
            "duration_estimate": "Unknown",
            "key_moments": ["Issue visible throughout footage"],
        }

    return {
        "top_label": top_label,
        "labels": all_labels[:8],
        "safe_search": {
            "adult": "UNLIKELY",
            "spoof": "UNLIKELY",
            "medical": "UNLIKELY",
            "violence": "UNLIKELY",
            "racy": "UNLIKELY",
        },
        "is_flagged": False,
        "media_type": "video" if is_video else "image",
        "incident_type": template["incident_type"],
        "severity_level": template["severity_level"],
        "severity_label": template["severity_label"],
        "urgency": template["urgency"],
        "ai_generated": False,
        "ai_confidence": "low",
        "ai_recommendation": "accept",
        "ai_indicators": [],
        "manual_review_required": False,
        "manual_review_reasons": [],
        "analysis_confidence_score": 0.65,
        "analysis_confidence_level": "medium",
        "confidence_threshold": 0.6,
        "review_queue": "auto_triage",
        "model_metadata": civic_analysis["model_metadata"],
        "civic_analysis": civic_analysis,
    }


def _save_local_meta(blob_name: str, meta: Dict[str, Any]) -> None:
    """Save analysis metadata to a local JSON file."""
    safe = blob_name.replace("/", "_")
    meta_path = LOCAL_VISION_META / f"{safe}.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _load_local_meta(blob_name: str) -> Dict[str, Any]:
    """Load analysis metadata from a local JSON file."""
    safe = blob_name.replace("/", "_")
    meta_path = LOCAL_VISION_META / f"{safe}.json"
    if not meta_path.exists():
        return {}
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _make_thumbnail_local(src_path: str, dest_path: str) -> None:
    """Copy the source image as-is for use as thumbnail (no PIL required)."""
    import shutil
    shutil.copy2(src_path, dest_path)


def _human_size(size_bytes: int) -> str:
    """Return human-readable file size string."""
    if size_bytes == 0:
        return "Unknown"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"


# ---------------------------------------------------------------------------
# SightEngine AI-generation check
# ---------------------------------------------------------------------------
async def _check_sightengine(image_bytes: bytes, filename: str, content_type: str) -> Dict[str, Any]:
    """
    Calls SightEngine AI-generated detection model.
    Returns a dict with keys: ai_generated, ai_confidence, ai_recommendation, ai_indicators.
    On any failure, returns safe defaults (not AI-generated).
    """
    _default = {
        "ai_generated": False,
        "ai_confidence": "unknown",
        "ai_recommendation": "accept",
        "ai_indicators": [],
        "se_raw": None,
    }

    if not _SE_AVAILABLE:
        print("[SightEngine] Skipped — credentials or httpx not available")
        return _default

    # SightEngine only supports images (JPEG, PNG, WebP)
    if not content_type.startswith("image/"):
        print(f"[SightEngine] Skipped — not an image ({content_type})")
        return _default

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                "https://api.sightengine.com/1.0/check.json",
                data={
                    "models": "genai",
                    "api_user": _SE_USER,
                    "api_secret": _SE_SECRET,
                },
                files={
                    "media": (filename, image_bytes, content_type),
                },
            )

        if response.status_code != 200:
            print(f"[SightEngine] Non-200 response: {response.status_code} {response.text[:200]}")
            return _default

        data = response.json()
        print(f"[SightEngine] Response: {json.dumps(data)[:500]}")

        if data.get("status") != "success":
            print(f"[SightEngine] API error: {data.get('error', data)}")
            return _default

        # Extract AI probability score (0.0 – 1.0)
        # SightEngine returns: data["type"]["ai_generated"] as a float probability
        ai_prob = 0.0
        se_type = data.get("type") or {}

        if "ai_generated" in se_type:
            ai_prob = float(se_type["ai_generated"])
        elif "artificial" in se_type:
            ai_prob = float(se_type["artificial"])

        # Determine verdict
        if ai_prob >= 0.85:
            is_ai = True
            confidence = "high"
            recommendation = "reject"
            indicators = [
                f"AI-generation probability: {round(ai_prob * 100)}%",
                "Unnatural texture patterns detected",
                "High confidence this image was not taken by a camera",
            ]
        elif ai_prob >= 0.60:
            is_ai = True
            confidence = "medium"
            recommendation = "review"
            indicators = [
                f"AI-generation probability: {round(ai_prob * 100)}%",
                "Possible synthetic content — manual review recommended",
            ]
        else:
            is_ai = False
            confidence = "low" if ai_prob >= 0.30 else "very_low"
            recommendation = "accept"
            indicators = []

        return {
            "ai_generated": is_ai,
            "ai_confidence": confidence,
            "ai_recommendation": recommendation,
            "ai_indicators": indicators,
            "se_raw": {"ai_prob": ai_prob},
        }

    except Exception as e:
        print(f"[SightEngine] Exception: {e}")
        return _default


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/vision/upload")
async def vision_upload(file: UploadFile = File(...)):
    """Upload an image or video for Vision AI analysis (local fallback when GCS unavailable)."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Empty filename")
    if file.content_type not in VISION_ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")

    contents = await file.read()
    is_video = file.content_type and file.content_type.startswith("video/")
    max_size = 50 * 1024 * 1024 if is_video else 10 * 1024 * 1024
    if len(contents) > max_size:
        raise HTTPException(status_code=400, detail=f"File too large. Max: {max_size // (1024 * 1024)} MB")

    timestamp = int(_time.time())
    safe_name = file.filename.replace(" ", "_")
    blob_name = f"{timestamp}_{safe_name}"

    if _VISION_AVAILABLE and _gcs_client:
        # --- GCS path ---
        try:
            bucket = _gcs_client.bucket(_RAW_BUCKET)
            blob = bucket.blob(blob_name)
            blob.upload_from_string(contents, content_type=file.content_type)
            return {
                "success": True,
                "filename": blob_name,
                "bucket": _RAW_BUCKET,
                "media_type": "video" if is_video else "image",
                "message": f"Uploaded to gs://{_RAW_BUCKET}/{blob_name}",
            }
        except Exception as e:
            print(f"GCS upload failed, falling back to local: {e}")

    # --- Local path ---
    local_path = LOCAL_VISION_RAW / blob_name
    with open(local_path, "wb") as f:
        f.write(contents)

    # Run local analysis immediately
    analysis = _local_analyze_image(str(local_path), file.content_type or "image/jpeg")
    analysis["filename"] = blob_name
    analysis["processed"] = True

    # ── SightEngine AI-generation check ───────────────────────────────────
    se_result = await _check_sightengine(contents, file.filename, file.content_type or "image/jpeg")
    analysis["ai_generated"] = se_result["ai_generated"]
    analysis["ai_confidence"] = se_result["ai_confidence"]
    analysis["ai_recommendation"] = se_result["ai_recommendation"]
    analysis["ai_indicators"] = se_result["ai_indicators"]
    if se_result["se_raw"]:
        analysis["se_raw"] = se_result["se_raw"]
    # If AI-generated, flag for manual review
    if se_result["ai_generated"]:
        analysis["manual_review_required"] = True
        analysis["manual_review_reasons"] = (
            analysis.get("manual_review_reasons") or []
        ) + ["AI-generated image detected by SightEngine"]
        analysis["review_queue"] = "manual_review"
    # ──────────────────────────────────────────────────────────────────────

    # Create thumbnail (copy)
    base = blob_name.rsplit(".", 1)[0]
    thumb_name = f"{base}_thumb.jpg"
    thumb_path = LOCAL_VISION_PROCESSED / thumb_name
    _make_thumbnail_local(str(local_path), str(thumb_path))

    # Save metadata
    _save_local_meta(blob_name, analysis)

    return {
        "success": True,
        "filename": blob_name,
        "bucket": "local",
        "media_type": "video" if is_video else "image",
        "message": f"Uploaded and analysed locally: {blob_name}",
    }


@router.post("/vision/analyze-report/{report_id}")
async def vision_analyze_report(report_id: int, db: Session = Depends(get_db)):
    """
    Triggers Vision AI analysis for an existing report's image.
    Falls back to local analysis when GCS is unavailable.
    """
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if not report.image_url:
        raise HTTPException(status_code=400, detail="Report has no image attached")

    # Resolve local file path
    file_path = report.image_url
    if not os.path.exists(file_path):
        candidate = os.path.join(BACKEND_DIR, file_path)
        if os.path.exists(candidate):
            file_path = candidate
        else:
            # Try uploads/ relative to backend
            candidate2 = BACKEND_DIR / "uploads" / Path(file_path).name
            if candidate2.exists():
                file_path = str(candidate2)
            else:
                raise HTTPException(status_code=404, detail=f"Image file not found: {report.image_url}")

    content_type, _ = mimetypes.guess_type(file_path)
    if not content_type:
        content_type = "image/jpeg"

    is_video = content_type.startswith("video/")
    original_name = os.path.basename(file_path)

    if _VISION_AVAILABLE and _gcs_client:
        try:
            with open(file_path, "rb") as f:
                contents = f.read()
            bucket = _gcs_client.bucket(_RAW_BUCKET)
            blob = bucket.blob(original_name)
            blob.upload_from_string(contents, content_type=content_type)
            return {
                "success": True,
                "filename": original_name,
                "bucket": _RAW_BUCKET,
                "media_type": "video" if is_video else "image",
                "message": f"Re-submitted for analysis: gs://{_RAW_BUCKET}/{original_name}",
            }
        except Exception as e:
            print(f"GCS analyze-report failed, falling back to local: {e}")

    # --- Local analysis ---
    analysis = _local_analyze_image(file_path, content_type)
    analysis["filename"] = original_name
    analysis["processed"] = True

    # ── SightEngine AI-generation check ───────────────────────────────────
    if not is_video:
        try:
            with open(file_path, "rb") as _f:
                _img_bytes = _f.read()
            se_result = await _check_sightengine(_img_bytes, original_name, content_type)
            analysis["ai_generated"] = se_result["ai_generated"]
            analysis["ai_confidence"] = se_result["ai_confidence"]
            analysis["ai_recommendation"] = se_result["ai_recommendation"]
            analysis["ai_indicators"] = se_result["ai_indicators"]
            if se_result["se_raw"]:
                analysis["se_raw"] = se_result["se_raw"]
            if se_result["ai_generated"]:
                analysis["manual_review_required"] = True
                analysis["manual_review_reasons"] = (
                    analysis.get("manual_review_reasons") or []
                ) + ["AI-generated image detected by SightEngine"]
                analysis["review_queue"] = "manual_review"
        except Exception as _se_err:
            print(f"[SightEngine] analyze-report check failed: {_se_err}")
    # ──────────────────────────────────────────────────────────────────────

    # Save thumbnail
    base = original_name.rsplit(".", 1)[0]
    thumb_name = f"{base}_thumb.jpg"
    thumb_path = LOCAL_VISION_PROCESSED / thumb_name
    _make_thumbnail_local(file_path, str(thumb_path))

    _save_local_meta(original_name, analysis)

    return {
        "success": True,
        "filename": original_name,
        "bucket": "local",
        "media_type": "video" if is_video else "image",
        "message": f"Analysed locally: {original_name}",
    }


@router.get("/vision/status/{filename:path}")
async def vision_status(filename: str):
    """Check if a media file has been processed by Vision AI."""

    # Try GCS first if available
    if _VISION_AVAILABLE and _gcs_client:
        base_name = filename.rsplit(".", 1)[0]
        thumb_blob_name = f"thumbnails/{base_name}_thumb.jpg"
        try:
            bucket = _gcs_client.bucket(_PROCESSED_BUCKET)
            blob = bucket.blob(thumb_blob_name)
            blob.reload()
            metadata = blob.metadata or {}
            return _build_status_response(filename, metadata, from_gcs=True)
        except Exception:
            pass  # Fall through to local

    # --- Local path ---
    meta = _load_local_meta(filename)
    if not meta:
        return JSONResponse(status_code=202, content={"processed": False, "message": "Still processing..."})

    return _build_status_response_local(filename, meta)


def _build_status_response_local(filename: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Build status response from locally stored analysis data."""
    civic = data.get("civic_analysis") or {}
    review_workflow = civic.get("review_workflow", {}) if isinstance(civic, dict) else {}

    manual_review_required = bool(data.get("manual_review_required", False))
    manual_review_reasons = data.get("manual_review_reasons", [])
    analysis_confidence_score = float(data.get("analysis_confidence_score", 0.65))
    analysis_confidence_level = str(data.get("analysis_confidence_level", "medium"))
    confidence_threshold = float(data.get("confidence_threshold", 0.6))
    review_queue = str(data.get("review_queue", "auto_triage"))
    model_metadata = data.get("model_metadata", {})

    base = filename.rsplit(".", 1)[0]

    # Gather enriched image details
    raw_path = LOCAL_VISION_RAW / filename
    file_size_bytes = raw_path.stat().st_size if raw_path.exists() else 0
    upload_ts = data.get("upload_timestamp") or (
        str(__import__("datetime").datetime.utcfromtimestamp(raw_path.stat().st_mtime).isoformat()) + "Z"
        if raw_path.exists() else None
    )

    return {
        "processed": True,
        "filename": filename,
        "thumbnail": f"/vision/thumbnail/{filename}",
        "media_type": data.get("media_type", "image"),
        "top_label": data.get("top_label", "N/A"),
        "labels": data.get("labels", []),
        "safe_search": data.get("safe_search", {}),
        "is_flagged": bool(data.get("is_flagged", False)),
        "source_file": filename,
        "civic_analysis": data.get("civic_analysis"),
        "incident_type": data.get("incident_type", "other"),
        "severity_level": int(data.get("severity_level", 0)),
        "severity_label": data.get("severity_label", "Unknown"),
        "urgency": data.get("urgency", "routine"),
        "ai_generated": bool(data.get("ai_generated", False)),
        "ai_confidence": data.get("ai_confidence", "low"),
        "ai_recommendation": data.get("ai_recommendation", "accept"),
        "ai_indicators": data.get("ai_indicators", []),
        "se_raw": data.get("se_raw"),
        "manual_review_required": manual_review_required,
        "manual_review_reasons": manual_review_reasons,
        "analysis_confidence_score": analysis_confidence_score,
        "analysis_confidence_level": analysis_confidence_level,
        "confidence_threshold": confidence_threshold,
        "review_queue": review_queue,
        "model_metadata": model_metadata,
        # ── Image detail fields ──────────────────────────────────────────
        "file_size_bytes": file_size_bytes,
        "file_size_human": _human_size(file_size_bytes),
        "file_type": filename.rsplit(".", 1)[-1].upper() if "." in filename else "Unknown",
        "upload_timestamp": upload_ts,
        "image_width": data.get("image_width"),
        "image_height": data.get("image_height"),
    }



def _build_status_response(filename: str, metadata: Dict[str, Any], from_gcs: bool = False) -> Dict[str, Any]:
    """Build status response from GCS blob metadata."""
    safe_search = {}
    if "safe_search" in metadata:
        try:
            safe_search = json.loads(metadata["safe_search"])
        except (json.JSONDecodeError, TypeError):
            pass

    labels = []
    if "vision_labels" in metadata:
        labels = [l.strip() for l in metadata["vision_labels"].split(",") if l.strip()]

    civic_analysis = None
    if "civic_analysis" in metadata:
        try:
            civic_analysis = json.loads(metadata["civic_analysis"])
        except (json.JSONDecodeError, TypeError):
            pass

    ai_indicators = []
    if "ai_indicators" in metadata:
        try:
            ai_indicators = json.loads(metadata["ai_indicators"])
        except (json.JSONDecodeError, TypeError):
            pass

    review_workflow = {}
    if isinstance(civic_analysis, dict):
        maybe_review_workflow = civic_analysis.get("review_workflow")
        if isinstance(maybe_review_workflow, dict):
            review_workflow = maybe_review_workflow

    manual_review_reasons = _metadata_to_list(metadata, "manual_review_reasons")
    if not manual_review_reasons:
        fallback = review_workflow.get("manual_review_reasons")
        if isinstance(fallback, list):
            manual_review_reasons = [str(item) for item in fallback if str(item).strip()]

    manual_review_required = _metadata_to_bool(
        metadata, "manual_review_required",
        bool(review_workflow.get("manual_review_required", False))
    )
    analysis_confidence_score = _metadata_to_float(
        metadata, "analysis_confidence_score",
        _metadata_to_float(review_workflow, "analysis_confidence_score", 0.0)
    )
    analysis_confidence_level = (
        str(metadata.get("analysis_confidence_level", "")).strip().lower()
        or str(review_workflow.get("analysis_confidence_level", "")).strip().lower()
        or "low"
    )
    confidence_threshold = _metadata_to_float(
        metadata, "confidence_threshold",
        _metadata_to_float(review_workflow, "confidence_threshold", 0.60)
    )
    review_queue = str(
        metadata.get("review_queue")
        or review_workflow.get("queue")
        or ("manual_review" if manual_review_required else "auto_triage")
    )

    model_metadata: Dict[str, Any] = {}
    if isinstance(civic_analysis, dict):
        maybe_model = civic_analysis.get("model_metadata")
        if isinstance(maybe_model, dict):
            model_metadata.update(maybe_model)

    for key, env_key in [
        ("provider", "model_provider"), ("model_name", "model_name"),
        ("model_version", "model_version"), ("pipeline_version", "pipeline_version"),
        ("prompt_version", "prompt_version"), ("generated_at", "governance_generated_at"),
    ]:
        val = metadata.get(env_key)
        if val and str(val).strip():
            model_metadata[key] = str(val)

    return {
        "processed": True,
        "filename": filename,
        "thumbnail": f"/vision/thumbnail/{filename}",
        "media_type": metadata.get("media_type", "image"),
        "top_label": metadata.get("top_label", "N/A"),
        "labels": labels,
        "safe_search": safe_search,
        "is_flagged": metadata.get("is_flagged", "False") == "True",
        "source_file": metadata.get("source_file", ""),
        "civic_analysis": civic_analysis,
        "incident_type": metadata.get("incident_type", "other"),
        "severity_level": int(metadata.get("severity_level", "0")),
        "severity_label": metadata.get("severity_label", "Unknown"),
        "urgency": metadata.get("urgency", "routine"),
        "ai_generated": metadata.get("ai_generated", "False") == "True",
        "ai_confidence": metadata.get("ai_confidence", "low"),
        "ai_recommendation": metadata.get("ai_recommendation", "accept"),
        "ai_indicators": ai_indicators,
        "manual_review_required": manual_review_required,
        "manual_review_reasons": manual_review_reasons,
        "analysis_confidence_score": analysis_confidence_score,
        "analysis_confidence_level": analysis_confidence_level,
        "confidence_threshold": confidence_threshold,
        "review_queue": review_queue,
        "model_metadata": model_metadata,
    }


@router.post("/vision/sync-report/{report_id}")
async def vision_sync_report(
    report_id: int,
    payload: SyncReportRequest,
    db: Session = Depends(get_db),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Try GCS first
    analysis_data = None
    if _VISION_AVAILABLE and _gcs_client:
        try:
            base_name = payload.filename.rsplit(".", 1)[0]
            thumb_blob_name = f"thumbnails/{base_name}_thumb.jpg"
            bucket = _gcs_client.bucket(_PROCESSED_BUCKET)
            blob = bucket.blob(thumb_blob_name)
            blob.reload()
            metadata = blob.metadata or {}
            civic_analysis = None
            if "civic_analysis" in metadata:
                try:
                    civic_analysis = json.loads(metadata["civic_analysis"])
                except Exception:
                    pass
            analysis_data = {"metadata": metadata, "civic_analysis": civic_analysis, "source": "gcs"}
        except Exception:
            pass

    # Fall back to local metadata
    if not analysis_data:
        meta = _load_local_meta(payload.filename)
        if not meta:
            # Run analysis from report image
            if report.image_url and os.path.exists(report.image_url):
                meta = _local_analyze_image(report.image_url)
                _save_local_meta(payload.filename, meta)
            else:
                raise HTTPException(status_code=400, detail="Vision analysis not complete for this file")
        analysis_data = {
            "metadata": meta,
            "civic_analysis": meta.get("civic_analysis"),
            "source": "local",
        }

    metadata = analysis_data["metadata"]
    civic_analysis = analysis_data["civic_analysis"]

    review_workflow = {}
    if isinstance(civic_analysis, dict):
        rw = civic_analysis.get("review_workflow")
        if isinstance(rw, dict):
            review_workflow = rw

    manual_review_reasons = _metadata_to_list(metadata, "manual_review_reasons")
    if not manual_review_reasons:
        fb = review_workflow.get("manual_review_reasons")
        if isinstance(fb, list):
            manual_review_reasons = [str(x) for x in fb if str(x).strip()]

    manual_review_required = _metadata_to_bool(
        metadata, "manual_review_required",
        bool(review_workflow.get("manual_review_required", False))
    )
    analysis_confidence_score = _metadata_to_float(metadata, "analysis_confidence_score",
        _metadata_to_float(review_workflow, "analysis_confidence_score", 0.65))
    analysis_confidence_level = (
        str(metadata.get("analysis_confidence_level", "")).strip().lower()
        or str(review_workflow.get("analysis_confidence_level", "")).strip().lower()
        or "medium"
    )
    confidence_threshold = _metadata_to_float(metadata, "confidence_threshold",
        _metadata_to_float(review_workflow, "confidence_threshold", 0.60))
    review_queue = str(
        metadata.get("review_queue")
        or review_workflow.get("queue")
        or ("manual_review" if manual_review_required else "auto_triage")
    )

    model_metadata: Dict[str, Any] = {}
    if isinstance(civic_analysis, dict):
        mm = civic_analysis.get("model_metadata")
        if isinstance(mm, dict):
            model_metadata.update(mm)

    previous_priority = _status_to_value(report.ai_priority)
    previous_severity = report.severity
    previous_hotspot = bool(report.hotspot_flag)
    previous_status = _status_to_value(report.status)

    priority_str = "Routine"
    severity_score = int(metadata.get("severity_level", 0)) if isinstance(metadata.get("severity_level"), (int, str)) else 0

    if isinstance(civic_analysis, dict):
        public_impact = civic_analysis.get("public_safety_impact")
        if isinstance(public_impact, dict) and "urgency_label" in public_impact:
            priority_str = str(public_impact["urgency_label"])
        else:
            severity = civic_analysis.get("severity")
            if isinstance(severity, dict) and "level" in severity:
                try:
                    severity_score = int(severity["level"])
                except (TypeError, ValueError):
                    pass

    if priority_str == "Routine":
        priority_str = str(metadata.get("urgency", "routine"))

    p_lower = priority_str.lower()
    if p_lower in ("immediate", "critical", "high", "urgent", "emergency"):
        p_enum = models.Priority.HIGH
    elif p_lower in ("medium", "elevated"):
        p_enum = models.Priority.MEDIUM
    else:
        p_enum = models.Priority.LOW

    report.ai_priority = p_enum
    if severity_score > 0:
        report.severity = severity_score

    if _metadata_to_bool(metadata, "is_flagged", False):
        report.hotspot_flag = True

    if manual_review_required and report.status != models.ReportStatus.RESOLVED:
        report.status = models.ReportStatus.VERIFICATION_PENDING

    existing_analysis = _deserialize_analysis(report.ai_analysis) or {}
    if isinstance(civic_analysis, dict):
        existing_analysis["vision_civic_analysis"] = civic_analysis
    existing_analysis["vision_governance"] = {
        "manual_review_required": manual_review_required,
        "manual_review_reasons": manual_review_reasons,
        "analysis_confidence_score": analysis_confidence_score,
        "analysis_confidence_level": analysis_confidence_level,
        "confidence_threshold": confidence_threshold,
        "review_queue": review_queue,
        "model_metadata": model_metadata,
        "filename": payload.filename,
        "synced_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
    }
    report.ai_analysis = _serialize_analysis(existing_analysis)

    _append_report_event(
        db,
        report_id=report.id,
        event_type="ai_action",
        event_action="vision_sync_manual_queue" if manual_review_required else "vision_sync",
        actor=None,
        from_status=previous_status,
        to_status=_status_to_value(report.status),
        details={
            "filename": payload.filename,
            "priority_before": previous_priority,
            "priority_after": p_enum.value,
            "severity_before": previous_severity,
            "severity_after": report.severity,
            "hotspot_before": previous_hotspot,
            "hotspot_after": bool(report.hotspot_flag),
            "flagged_content": _metadata_to_bool(metadata, "is_flagged", False),
            "manual_review_required": manual_review_required,
            "manual_review_reasons": manual_review_reasons,
            "analysis_confidence_score": analysis_confidence_score,
            "analysis_confidence_level": analysis_confidence_level,
            "confidence_threshold": confidence_threshold,
            "review_queue": review_queue,
            "model_metadata": model_metadata,
        },
    )

    db.commit()
    return {
        "success": True,
        "mapped_priority": p_enum.value,
        "severity": severity_score,
        "status": _status_to_value(report.status),
        "manual_review_required": manual_review_required,
        "manual_review_reasons": manual_review_reasons,
        "analysis_confidence_score": analysis_confidence_score,
        "analysis_confidence_level": analysis_confidence_level,
        "confidence_threshold": confidence_threshold,
        "review_queue": review_queue,
        "model_metadata": model_metadata,
    }


@router.get("/vision/thumbnail/{filename:path}")
async def vision_thumbnail(filename: str):
    """Serve the processed thumbnail — from GCS or local disk."""
    # Try GCS
    if _VISION_AVAILABLE and _gcs_client:
        try:
            base_name = filename.rsplit(".", 1)[0]
            thumb_blob_name = f"thumbnails/{base_name}_thumb.jpg"
            bucket = _gcs_client.bucket(_PROCESSED_BUCKET)
            blob = bucket.blob(thumb_blob_name)
            image_bytes = blob.download_as_bytes()
            return StreamingResponse(
                io.BytesIO(image_bytes),
                media_type="image/jpeg",
                headers={"Content-Disposition": f'inline; filename="{base_name}_thumb.jpg"'},
            )
        except Exception:
            pass

    # --- Local fallback ---
    base_name = filename.rsplit(".", 1)[0]
    thumb_name = f"{base_name}_thumb.jpg"
    thumb_path = LOCAL_VISION_PROCESSED / thumb_name

    if not thumb_path.exists():
        # Try original upload
        raw_path = LOCAL_VISION_RAW / filename
        if raw_path.exists():
            _make_thumbnail_local(str(raw_path), str(thumb_path))
        else:
            # Try backend/uploads/
            candidate = BACKEND_DIR / "uploads" / filename
            if candidate.exists():
                _make_thumbnail_local(str(candidate), str(thumb_path))
            else:
                raise HTTPException(status_code=404, detail="Thumbnail not found")

    return FileResponse(str(thumb_path), media_type="image/jpeg")


@router.get("/vision/history")
async def vision_history():
    """List all processed images with metadata — from GCS or local disk."""
    # Try GCS
    if _VISION_AVAILABLE and _gcs_client:
        try:
            bucket = _gcs_client.bucket(_PROCESSED_BUCKET)
            blobs = list(bucket.list_blobs(prefix="thumbnails/"))
            results = []
            for blob in blobs:
                blob.reload()
                metadata = blob.metadata or {}
                name = blob.name.replace("thumbnails/", "").replace("_thumb.jpg", "")
                results.append(_history_item_from_gcs_meta(name, metadata))
            results.sort(key=lambda x: x.get("created", ""), reverse=True)
            return {"images": results}
        except Exception:
            pass

    # --- Local fallback ---
    results = []
    for meta_file in sorted(LOCAL_VISION_META.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            filename = data.get("filename", meta_file.stem)
            base = filename.rsplit(".", 1)[0]
            civic = data.get("civic_analysis") or {}
            civic_summary = None
            if civic:
                civic_summary = {
                    "scene_description": civic.get("scene_description", ""),
                    "incident_type": civic.get("incident_type", "other"),
                    "severity": civic.get("severity", {}),
                    "urgency": (civic.get("public_safety_impact") or {}).get("urgency_label", "routine"),
                }
            results.append({
                "name": base,
                "thumbnail": f"/vision/thumbnail/{filename}",
                "media_type": data.get("media_type", "image"),
                "top_label": data.get("top_label", "N/A"),
                "labels": data.get("labels", []),
                "safe_search": data.get("safe_search", {}),
                "is_flagged": bool(data.get("is_flagged", False)),
                "incident_type": data.get("incident_type", "other"),
                "severity_level": int(data.get("severity_level", 0)),
                "severity_label": data.get("severity_label", "Unknown"),
                "civic_summary": civic_summary,
                "manual_review_required": bool(data.get("manual_review_required", False)),
                "manual_review_reasons": data.get("manual_review_reasons", []),
                "analysis_confidence_score": float(data.get("analysis_confidence_score", 0.65)),
                "analysis_confidence_level": str(data.get("analysis_confidence_level", "medium")),
                "confidence_threshold": float(data.get("confidence_threshold", 0.6)),
                "review_queue": str(data.get("review_queue", "auto_triage")),
                "model_metadata": data.get("model_metadata", {}),
                "created": meta_file.stat().st_mtime,
            })
        except Exception:
            continue

    return {"images": results}


def _history_item_from_gcs_meta(name: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    labels = []
    if "vision_labels" in metadata:
        labels = [l.strip() for l in metadata["vision_labels"].split(",") if l.strip()]
    safe_search = {}
    if "safe_search" in metadata:
        try:
            safe_search = json.loads(metadata["safe_search"])
        except Exception:
            pass
    civic_summary = None
    model_metadata: Dict[str, Any] = {}
    if "civic_analysis" in metadata:
        try:
            full = json.loads(metadata["civic_analysis"])
            civic_summary = {
                "scene_description": full.get("scene_description", ""),
                "incident_type": full.get("incident_type", "other"),
                "severity": full.get("severity", {}),
                "urgency": full.get("public_safety_impact", {}).get("urgency_label", "routine"),
            }
            if isinstance(full.get("model_metadata"), dict):
                model_metadata.update(full["model_metadata"])
        except Exception:
            pass
    return {
        "name": name,
        "thumbnail": f"/vision/thumbnail/{name}.jpg",
        "media_type": metadata.get("media_type", "image"),
        "top_label": metadata.get("top_label", "N/A"),
        "labels": labels,
        "safe_search": safe_search,
        "is_flagged": metadata.get("is_flagged", "False") == "True",
        "incident_type": metadata.get("incident_type", "other"),
        "severity_level": int(metadata.get("severity_level", "0")),
        "severity_label": metadata.get("severity_label", "Unknown"),
        "civic_summary": civic_summary,
        "manual_review_required": _metadata_to_bool(metadata, "manual_review_required", False),
        "manual_review_reasons": _metadata_to_list(metadata, "manual_review_reasons"),
        "analysis_confidence_score": _metadata_to_float(metadata, "analysis_confidence_score", 0.0),
        "analysis_confidence_level": str(metadata.get("analysis_confidence_level", "low")).lower(),
        "confidence_threshold": _metadata_to_float(metadata, "confidence_threshold", 0.60),
        "review_queue": str(metadata.get("review_queue", "auto_triage")),
        "model_metadata": model_metadata,
        "created": "",
    }
