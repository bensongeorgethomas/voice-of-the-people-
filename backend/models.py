from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum as SQLEnum, Text, Boolean
from sqlalchemy.orm import relationship, declarative_base
import enum
from datetime import datetime

Base = declarative_base()

class UserRole(str, enum.Enum):
    CITIZEN = "Citizen"
    ADMIN = "Admin"
    FIELD_WORKER = "FieldWorker"
    MUNICIPAL_ADMIN = "MunicipalAdmin"

class ReportStatus(str, enum.Enum):
    PENDING = "Pending"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    VERIFICATION_PENDING = "Verification Pending"
    RESOLVED = "Resolved"

class Priority(str, enum.Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    # MySQL Fix: Added String(255)
    email = Column(String(255), unique=True, index=True)
    password_hash = Column(String(255))
    role = Column(String(50), default="Citizen")
    approval_status = Column(String(20), default="Approved", nullable=False)
    name = Column(String(255))
    phone = Column(String(50), nullable=True) 
    department = Column(String(100), nullable=True)
    shift_start = Column(DateTime, nullable=True) # Tracks when the user logged in for the day
    current_location = Column(String(255), nullable=True) # Tracks where the worker is working
    sent_messages = relationship(
        "Message",
        foreign_keys="Message.sender_id",
        back_populates="sender",
        cascade="all, delete-orphan",
    )
    received_messages = relationship(
        "Message",
        foreign_keys="Message.recipient_id",
        back_populates="recipient",
        cascade="all, delete-orphan",
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
    recipient = relationship("User", foreign_keys=[recipient_id], back_populates="received_messages")

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    # MySQL Fix: Added lengths or changed to Text
    category = Column(String(100))
    lat = Column(Float)
    long = Column(Float)
    description = Column(Text) # Changed to Text for longer descriptions
    status = Column(String(50), default="Pending")
    severity = Column(Integer) 
    ai_priority = Column(String(50), default="Low")
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    satisfaction_rating = Column(Integer, nullable=True)
    resolution_image_url = Column(String(500), nullable=True)
    ai_analysis = Column(Text, nullable=True)
    hotspot_flag = Column(Boolean, default=False)


    user = relationship("User")
    assignment = relationship("Assignment", back_populates="report", uselist=False)
    events = relationship("ReportEvent", back_populates="report", order_by="ReportEvent.created_at")
    # Open models.py and scroll to class Report(Base).

class Assignment(Base):
    __tablename__ = "assignments"
    
    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"))
    worker_id = Column(Integer, ForeignKey("users.id"))
    assigned_at = Column(DateTime, default=datetime.utcnow)
    
    report = relationship("Report", back_populates="assignment")
    worker = relationship("User")


class ReportEvent(Base):
    __tablename__ = "report_events"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False, index=True)
    event_action = Column(String(100), nullable=False)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_role = Column(String(50), nullable=True)
    actor_name = Column(String(255), nullable=True)
    actor_email = Column(String(255), nullable=True)
    from_status = Column(String(50), nullable=True)
    to_status = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    report = relationship("Report", back_populates="events")
    actor = relationship("User")
