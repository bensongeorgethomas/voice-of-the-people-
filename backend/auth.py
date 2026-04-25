# auth.py — Password helpers, token creation, and /auth routes
# Extracted from main.py with zero logic changes.

import traceback
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt as _bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from sqlalchemy.orm import Session

import models
from deps import (
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    APPROVAL_APPROVED,
    APPROVAL_PENDING,
    APPROVAL_REJECTED,
    SECRET_KEY,
    get_current_user,
    get_db,
    get_user_approval_status,
)
from schemas import Token, UserCreate, UserOut, CheckInRequest

router = APIRouter(prefix="/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Password helpers
# NOTE: Uses bcrypt directly (NOT passlib CryptContext) to avoid the
#       "password cannot be longer than 72 bytes" crash with bcrypt 4.x.
# ---------------------------------------------------------------------------

def verify_password(plain_password: str, hashed_password: str) -> bool:
    secret = plain_password.encode("utf-8")[:72]
    try:
        return _bcrypt.checkpw(secret, hashed_password.encode("utf-8"))
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    secret = password.encode("utf-8")[:72]
    return _bcrypt.hashpw(secret, _bcrypt.gensalt()).decode("utf-8")


# ---------------------------------------------------------------------------
# Token creation
# ---------------------------------------------------------------------------

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Map role string to the correct enum (handle both value and name)
    # All keys are uppercase with underscores removed for consistent matching
    role_map_upper = {
        "CITIZEN": models.UserRole.CITIZEN,
        "ADMIN": models.UserRole.ADMIN,
        "FIELDWORKER": models.UserRole.FIELD_WORKER,
        "MUNICIPALADMIN": models.UserRole.MUNICIPAL_ADMIN,
    }

    # Normalize the input: uppercase and remove underscores
    normalized_role = user.role.upper().replace("_", "")
    role_enum = role_map_upper.get(normalized_role, models.UserRole.CITIZEN)

    if role_enum == models.UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Admin accounts cannot be created through public signup"
        )

    approval_status = (
        APPROVAL_PENDING
        if role_enum == models.UserRole.MUNICIPAL_ADMIN
        else APPROVAL_APPROVED
    )

    hashed_password = get_password_hash(user.password)
    new_user = models.User(
        email=user.email,
        password_hash=hashed_password,
        name=user.name,
        phone=user.phone,
        role=role_enum,
        approval_status=approval_status,
        department=user.department
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if role_enum == models.UserRole.MUNICIPAL_ADMIN:
        return {
            "access_token": None,
            "token_type": None,
            "role": getattr(new_user.role, 'value', new_user.role),
            "name": new_user.name,
            "approval_status": new_user.approval_status,
            "message": "Registration submitted. Awaiting Admin approval.",
            "department": new_user.department
        }

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": new_user.email}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": getattr(new_user.role, 'value', new_user.role),
        "name": new_user.name,
        "approval_status": new_user.approval_status,
        "department": new_user.department
    }


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    try:
        user = db.query(models.User).filter(models.User.email == form_data.username).first()
        if not user or not verify_password(form_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if user.role == models.UserRole.MUNICIPAL_ADMIN:
            approval_status = get_user_approval_status(user)
            if approval_status == APPROVAL_PENDING:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Municipal admin account is pending Admin approval"
                )
            if approval_status == APPROVAL_REJECTED:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Municipal admin account request was rejected by Admin"
                )

        now = datetime.utcnow()
        if user.role == models.UserRole.MUNICIPAL_ADMIN:
            if not user.shift_start or (now - user.shift_start).total_seconds() > 16 * 3600:
                user.shift_start = now
                db.commit()
                db.refresh(user)

        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "role": getattr(user.role, 'value', user.role),
            "name": user.name,
            "approval_status": get_user_approval_status(user),
            "department": user.department,
            "shift_start": user.shift_start
        }
    except Exception as e:
        with open("last_500.txt", "w") as f:
            f.write(traceback.format_exc())
            
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-in")
def worker_checkin(
    data: CheckInRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in [models.UserRole.MUNICIPAL_ADMIN, models.UserRole.FIELD_WORKER]:
        raise HTTPException(status_code=403, detail="Not authorized to check in")
    
    current_user.shift_start = datetime.utcnow()
    current_user.current_location = data.task_name
    db.commit()
    db.refresh(current_user)
    return {
        "message": "Checked in successfully",
        "shift_start": current_user.shift_start,
        "task_name": current_user.current_location
    }

@router.post("/logout")
def worker_logout(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in [models.UserRole.MUNICIPAL_ADMIN, models.UserRole.FIELD_WORKER]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    current_user.shift_start = None
    current_user.current_location = None
    db.commit()
    return {"message": "Logged out and timer reset"}


@router.get("/me", response_model=UserOut)
async def get_current_user_profile(
    current_user: models.User = Depends(get_current_user),
):
    """Get the current authenticated user's profile information"""
    return current_user
