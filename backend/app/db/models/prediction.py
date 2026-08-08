import uuid
from sqlalchemy import Column, Float, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base
from datetime import datetime, timezone
from app.db.base import utcnow

class Prediction(Base):
    __tablename__ = "predictions"
    id                 = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id         = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    observation_id     = Column(UUID(as_uuid=True), ForeignKey("observations.id", ondelete="SET NULL"), nullable=True)
    sepsis_probability = Column(Float, nullable=False)
    risk_level         = Column(String(10), nullable=False, index=True)
    shap_values        = Column(JSONB, nullable=True)
    top_features       = Column(JSONB, nullable=True)
    feature_vector     = Column(JSONB, nullable=True)
    model_version      = Column(String(20), nullable=False, default="v1.0")
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    created_at   = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    patient     = relationship("Patient",     back_populates="predictions")
    observation = relationship("Observation", back_populates="prediction")
    alerts      = relationship("Alert",       back_populates="prediction")

    __table_args__ = (
        Index("ix_predictions_patient_predicted", "patient_id", "predicted_at"),
        Index("ix_predictions_risk_level", "risk_level", "predicted_at"),
    )