import uuid
from sqlalchemy import Column, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin, utcnow


class DoctorPatientAssignment(Base, TimestampMixin):
    __tablename__ = "doctor_patient_assignments"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doctor_id     = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id    = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_at   = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    unassigned_at = Column(DateTime(timezone=True), nullable=True)
    is_active     = Column(Boolean, default=True, nullable=False, index=True)

    doctor  = relationship("User")
    patient = relationship("Patient")

    __table_args__ = (
        Index("ix_dpa_patient_active", "patient_id", "is_active"),
        Index("ix_dpa_doctor_active", "doctor_id", "is_active"),
    )
