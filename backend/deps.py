# deps.py — Database dependency, get_current_user, and permission helpers
# Extracted from main.py with zero logic changes.

import os
from typing import List

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import models
from database import SessionLocal

# ---------------------------------------------------------------------------
# Constants (duplicated here so every router can import from deps without
# needing to know about main.py)
# ---------------------------------------------------------------------------

SECRET_KEY = os.getenv("VOICE_SECRET") or "CHANGE_THIS_SECRET"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

APPROVAL_PENDING = "Pending"
APPROVAL_APPROVED = "Approved"
APPROVAL_REJECTED = "Rejected"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


# ---------------------------------------------------------------------------
# DB dependency
# ---------------------------------------------------------------------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# JWT / auth helpers
# ---------------------------------------------------------------------------

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception

    return user


# ---------------------------------------------------------------------------
# Approval / permission helpers
# ---------------------------------------------------------------------------

def get_user_approval_status(user: models.User) -> str:
    return getattr(user, "approval_status", APPROVAL_APPROVED) or APPROVAL_APPROVED


def is_admin_or_approved_municipal(user: models.User) -> bool:
    if user.role == models.UserRole.ADMIN:
        return True
    if user.role == models.UserRole.MUNICIPAL_ADMIN:
        return get_user_approval_status(user) == APPROVAL_APPROVED
    return False


# ---------------------------------------------------------------------------
# Chat permission helpers
# ---------------------------------------------------------------------------

def _allowed_chat_roles_for_sender(role: models.UserRole) -> List[models.UserRole]:
    return [
        models.UserRole.ADMIN,
        models.UserRole.MUNICIPAL_ADMIN,
        models.UserRole.FIELD_WORKER,
        models.UserRole.CITIZEN,
    ]


def _is_chat_eligible_user(user: models.User) -> bool:
    if user.role == models.UserRole.MUNICIPAL_ADMIN:
        return get_user_approval_status(user) == APPROVAL_APPROVED
    return True


def _can_send_message(sender: models.User, recipient: models.User) -> bool:
    if sender.id == recipient.id:
        return False
    if not _is_chat_eligible_user(sender) or not _is_chat_eligible_user(recipient):
        return False
    allowed_roles = _allowed_chat_roles_for_sender(sender.role)
    return recipient.role in allowed_roles


def _can_view_conversation(user_a: models.User, user_b: models.User) -> bool:
    return _can_send_message(user_a, user_b) or _can_send_message(user_b, user_a)
