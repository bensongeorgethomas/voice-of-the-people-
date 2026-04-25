# schemas.py — All Pydantic models for Voice of the People
# Extracted from main.py with zero logic changes.

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------------------------
# Auth / User
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    email: str
    password: str
    name: str
    phone: Optional[str] = None
    role: str = "Citizen"
    department: Optional[str] = None

class CheckInRequest(BaseModel):
    location: str


class Token(BaseModel):
    access_token: Optional[str] = None
    token_type: Optional[str] = None
    role: str
    name: str
    approval_status: Optional[str] = None
    message: Optional[str] = None
    department: Optional[str] = None
    shift_start: Optional[datetime] = None


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    phone: Optional[str] = None
    role: str
    approval_status: Optional[str] = None
    department: Optional[str] = None
    shift_start: Optional[datetime] = None
    current_location: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

class ReportOut(BaseModel):
    id: int
    category: str
    lat: float
    long: float
    description: str
    status: str
    severity: int
    ai_priority: str
    image_url: Optional[str] = None
    created_at: datetime
    assigned_worker: Optional[str] = None
    assigned_at: Optional[datetime] = None
    user_email: Optional[str] = None
    resolution_image_url: Optional[str] = None
    location: Optional[str] = None
    ai_analysis: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ReportEventOut(BaseModel):
    id: int
    report_id: int
    event_type: str
    event_action: str
    actor_id: Optional[int] = None
    actor_role: Optional[str] = None
    actor_name: Optional[str] = None
    actor_email: Optional[str] = None
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AssignmentRequest(BaseModel):
    worker_id: int

    model_config = ConfigDict(from_attributes=True)


class UpdateStatusSchema(BaseModel):
    status: str


class VerificationAction(str, enum.Enum):
    CONFIRM = "CONFIRM"
    REJECT = "REJECT"


class VerificationSchema(BaseModel):
    action: VerificationAction
    rating: Optional[int] = None
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Users / Approval
# ---------------------------------------------------------------------------

class MunicipalApprovalAction(str, enum.Enum):
    APPROVE = "approve"
    REJECT = "reject"


class MunicipalApprovalRequest(BaseModel):
    action: MunicipalApprovalAction


# ---------------------------------------------------------------------------
# Messaging
# ---------------------------------------------------------------------------

class MessageCreate(BaseModel):
    recipient_id: int
    content: str


class ChatContactOut(BaseModel):
    id: int
    name: str
    role: str
    approval_status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MessageOut(BaseModel):
    id: int
    sender_id: int
    recipient_id: int
    content: str
    created_at: datetime
    sender_name: Optional[str] = None
    sender_role: Optional[str] = None
    recipient_name: Optional[str] = None
    recipient_role: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Intelligence / Chatbot
# ---------------------------------------------------------------------------

class ChatbotReplyRequest(BaseModel):
    message: str
    original_message: Optional[str] = None
    language_code: str = "en-IN"
    language_name: str = "English"
    role: Optional[str] = None


class TTSRequest(BaseModel):
    text: str
    language_code: str = "en-IN"


# ---------------------------------------------------------------------------
# Vision
# ---------------------------------------------------------------------------

class SyncReportRequest(BaseModel):
    filename: str
