import uuid
from sqlalchemy import Column, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base
from datetime import datetime, timezone
from app.db.base import utcnow

class Observation(Base):
    __tablename__ = "observations"
    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id       = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    heart_rate       = Column(Float, nullable=True)
    systolic_bp      = Column(Float, nullable=True)
    diastolic_bp     = Column(Float, nullable=True)
    temperature      = Column(Float, nullable=True)
    spo2             = Column(Float, nullable=True)
    respiratory_rate = Column(Float, nullable=True)
    map_value        = Column(Float, nullable=True)
    wbc              = Column(Float, nullable=True)
    creatinine       = Column(Float, nullable=True)
    lactate          = Column(Float, nullable=True)
    glucose          = Column(Float, nullable=True)
    bilirubin        = Column(Float, nullable=True)
    platelets        = Column(Float, nullable=True)
    raw_vitals       = Column(JSONB, nullable=True)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    created_at  = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    patient    = relationship("Patient",    back_populates="observations")
    prediction = relationship("Prediction", back_populates="observation", uselist=False)

    __table_args__ = (Index("ix_observations_patient_recorded", "patient_id", "recorded_at"),)