import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

import models

DEFAULT_POSTGRES_URL = "postgresql+psycopg2://postgres:1234@localhost:5432/voice_of_people"


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    return url


def _build_engine(database_url: str):
    return create_engine(database_url, pool_pre_ping=True)


def _resolve_engine():
    explicit_url = os.getenv("DATABASE_URL") or os.getenv("SQLALCHEMY_DATABASE_URL")
    if explicit_url:
        normalized_url = _normalize_database_url(explicit_url.strip())
        return _build_engine(normalized_url), normalized_url, False

    postgres_engine = _build_engine(DEFAULT_POSTGRES_URL)
    with postgres_engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return postgres_engine, DEFAULT_POSTGRES_URL, False


engine, SQLALCHEMY_DATABASE_URL, USING_SQLITE_FALLBACK = _resolve_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    models.Base.metadata.create_all(bind=engine)
    _ensure_user_approval_status_column()
    _ensure_user_department_column()
    _ensure_user_attendance_columns()
    _ensure_report_ai_columns()


def _ensure_user_attendance_columns():
    inspector = inspect(engine)
    user_columns = [col["name"] for col in inspector.get_columns("users")]

    with engine.begin() as conn:
        if "shift_start" not in user_columns:
            conn.execute(
                text("ALTER TABLE users ADD COLUMN shift_start TIMESTAMP NULL")
            )
        if "current_location" not in user_columns:
            conn.execute(
                text("ALTER TABLE users ADD COLUMN current_location VARCHAR(255) NULL")
            )

def _ensure_user_approval_status_column():
    inspector = inspect(engine)
    user_columns = [col["name"] for col in inspector.get_columns("users")]

    if "approval_status" in user_columns:
        return

    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE users "
                "ADD COLUMN approval_status VARCHAR(20) NOT NULL DEFAULT 'Approved'"
            )
        )

def _ensure_user_department_column():
    inspector = inspect(engine)
    user_columns = [col["name"] for col in inspector.get_columns("users")]

    if "department" in user_columns:
        return

    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE users "
                "ADD COLUMN department VARCHAR(100) DEFAULT NULL"
            )
        )


def _ensure_report_ai_columns():
    inspector = inspect(engine)
    report_columns = [col["name"] for col in inspector.get_columns("reports")]

    with engine.begin() as conn:
        if "ai_analysis" not in report_columns:
            conn.execute(
                text(
                    "ALTER TABLE reports "
                    "ADD COLUMN ai_analysis TEXT"
                )
            )

        if "hotspot_flag" not in report_columns:
            conn.execute(
                text(
                    "ALTER TABLE reports "
                    "ADD COLUMN hotspot_flag BOOLEAN NOT NULL DEFAULT FALSE"
                )
            )
