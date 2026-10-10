import uuid, enum
from sqlalchemy import Column, String, Date, Time, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin


class AppointmentStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class Appointment(Base, TimestampMixin):
    __tablename__ = "appointments"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id  = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date       = Column(Date, nullable=False)
    time       = Column(Time, nullable=False)
    status     = Column(String(20), default=AppointmentStatus.SCHEDULED, nullable=False, index=True)

    patient = relationship("Patient")
    doctor  = relationship("User")

    __table_args__ = (
        Index("ix_appointments_doctor_date", "doctor_id", "date"),
        Index("ix_appointments_patient_date", "patient_id", "date"),
    )
