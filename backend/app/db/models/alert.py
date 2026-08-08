import uuid, enum
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin

class AlertStatus(str, enum.Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"

class AlertSeverity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id      = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_id   = Column(UUID(as_uuid=True), ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True)
    alert_type      = Column(String(50), nullable=False)
    severity        = Column(String(10), nullable=False, index=True)
    message         = Column(String(500), nullable=False)
    status          = Column(String(20), default=AlertStatus.OPEN, nullable=False, index=True)
    acknowledged_by = Column(String(100), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)

    patient    = relationship("Patient",    back_populates="alerts")
    prediction = relationship("Prediction", back_populates="alerts")

    __table_args__ = (
        Index("ix_alerts_patient_status", "patient_id", "status"),
        Index("ix_alerts_open", "status", "created_at"),
    )