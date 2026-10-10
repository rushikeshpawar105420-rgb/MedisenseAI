import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin, utcnow


class PatientDocument(Base, TimestampMixin):
    __tablename__ = "patient_documents"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id    = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by   = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    document_type = Column(String(50), nullable=False)
    file_name     = Column(String(255), nullable=False)
    file_path     = Column(String(500), nullable=False)
    notes         = Column(String(500), nullable=True)
    uploaded_at   = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    patient  = relationship("Patient")
    uploader = relationship("User")

    __table_args__ = (
        Index("ix_patient_documents_patient_uploaded", "patient_id", "uploaded_at"),
    )
