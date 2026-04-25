# messaging.py — All /messages routes and message serialization helper
# Extracted from main.py with zero logic changes.

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, joinedload

import models
from deps import (
    APPROVAL_APPROVED,
    get_current_user,
    get_db,
    get_user_approval_status,
    _allowed_chat_roles_for_sender,
    _is_chat_eligible_user,
    _can_send_message,
    _can_view_conversation,
)
from schemas import ChatContactOut, MessageCreate, MessageOut

router = APIRouter(tags=["messaging"])


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _serialize_message(message: models.Message) -> Dict[str, Any]:
    sender = getattr(message, "sender", None)
    recipient = getattr(message, "recipient", None)
    return {
        "id": message.id,
        "sender_id": message.sender_id,
        "recipient_id": message.recipient_id,
        "content": message.content,
        "created_at": message.created_at,
        "sender_name": sender.name if sender else None,
        "sender_role": getattr(sender.role, 'value', sender.role) if sender else None,
        "recipient_name": recipient.name if recipient else None,
        "recipient_role": getattr(recipient.role, 'value', recipient.role) if recipient else None,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/messages/contacts", response_model=List[ChatContactOut])
def get_message_contacts(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not _is_chat_eligible_user(current_user):
        raise HTTPException(status_code=403, detail="Chat access is not available for this account")

    allowed_roles = _allowed_chat_roles_for_sender(current_user.role)
    contacts_query = db.query(models.User).filter(
        models.User.id != current_user.id,
        models.User.role.in_(allowed_roles),
    )

    if models.UserRole.MUNICIPAL_ADMIN in allowed_roles:
        contacts_query = contacts_query.filter(
            or_(
                models.User.role != models.UserRole.MUNICIPAL_ADMIN,
                models.User.approval_status == APPROVAL_APPROVED,
            )
        )

    contacts = contacts_query.order_by(models.User.name.asc(), models.User.id.asc()).all()
    return [
        {
            "id": contact.id,
            "name": contact.name,
            "role": getattr(contact.role, 'value', contact.role),
            "approval_status": get_user_approval_status(contact)
            if contact.role == models.UserRole.MUNICIPAL_ADMIN
            else None,
        }
        for contact in contacts
    ]


@router.get("/messages", response_model=List[MessageOut])
def get_messages(
    with_user_id: int,
    limit: int = 300,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")

    other_user = db.query(models.User).filter(models.User.id == with_user_id).first()
    if not other_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not _can_view_conversation(current_user, other_user):
        raise HTTPException(status_code=403, detail="You are not allowed to view this conversation")

    messages = (
        db.query(models.Message)
        .options(joinedload(models.Message.sender), joinedload(models.Message.recipient))
        .filter(
            or_(
                and_(
                    models.Message.sender_id == current_user.id,
                    models.Message.recipient_id == with_user_id,
                ),
                and_(
                    models.Message.sender_id == with_user_id,
                    models.Message.recipient_id == current_user.id,
                ),
            )
        )
        .order_by(models.Message.created_at.asc(), models.Message.id.asc())
        .limit(limit)
        .all()
    )

    return [_serialize_message(message) for message in messages]


@router.post("/messages", response_model=MessageOut, status_code=201)
def send_message(
    payload: MessageCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not _is_chat_eligible_user(current_user):
        raise HTTPException(status_code=403, detail="Chat access is not available for this account")

    recipient = db.query(models.User).filter(models.User.id == payload.recipient_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found")

    if not _can_send_message(current_user, recipient):
        raise HTTPException(status_code=403, detail="You are not allowed to message this user")

    content = (payload.content or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(content) > 2000:
        raise HTTPException(status_code=400, detail="Message too long (max 2000 characters)")

    message = models.Message(
        sender_id=current_user.id,
        recipient_id=recipient.id,
        content=content,
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    # Attach already-loaded users for serialization without extra DB calls.
    message.sender = current_user
    message.recipient = recipient
    return _serialize_message(message)
