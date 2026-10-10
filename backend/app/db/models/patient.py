import uuid, enum
from sqlalchemy import Column, String, Integer, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin
from datetime import datetime, timezone
from app.db.base import utcnow

class PatientStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    DISCHARGED = "DISCHARGED"
    DECEASED = "DECEASED"
    TRANSFERRED = "TRANSFERRED"

class Patient(Base, TimestampMixin):
    __tablename__ = "patients"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_code = Column(String(20), unique=True, nullable=False, index=True)
    name         = Column(String(100), nullable=False)
    age          = Column(Integer, nullable=False)
    gender       = Column(String(10), nullable=False)
    ward         = Column(String(50), nullable=False)
    bed_number   = Column(String(10), nullable=False)
    diagnosis    = Column(String(200), nullable=True)

    status       = Column(Enum(PatientStatus), default=PatientStatus.ACTIVE, nullable=False, index=True)
    admitted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    
    admitted_by  = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    released_by  = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    released_at  = Column(DateTime(timezone=True), nullable=True)

    observations = relationship("Observation", back_populates="patient", cascade="all, delete-orphan")
    predictions  = relationship("Prediction",  back_populates="patient", cascade="all, delete-orphan")
    alerts       = relationship("Alert",       back_populates="patient", cascade="all, delete-orphan")