from sqlalchemy.orm import Session
from app.db.models.alert import Alert, AlertStatus
import uuid
from datetime import datetime, timezone

class AlertRepo:
    def __init__(self, db: Session):
        self.db = db

    def has_open_alert(self, patient_id: str, alert_type: str) -> bool:
        return self.db.query(Alert).filter(
            Alert.patient_id == uuid.UUID(patient_id),
            Alert.alert_type == alert_type,
            Alert.status == AlertStatus.OPEN
        ).first() is not None

    def create(self, data: dict) -> Alert:
        alert = Alert(**data)
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def get_all_open(self):
        return self.db.query(Alert).filter(
            Alert.status == AlertStatus.OPEN
        ).order_by(Alert.created_at.desc()).all()

    def get_by_patient(self, patient_id: str):
        return self.db.query(Alert).filter(
            Alert.patient_id == uuid.UUID(patient_id)
        ).order_by(Alert.created_at.desc()).all()

    def acknowledge(self, alert_id: str, acknowledged_by: str):
        alert = self.db.query(Alert).filter(
            Alert.id == uuid.UUID(alert_id)
        ).first()
        if not alert:
            return None
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_by = acknowledged_by
        alert.acknowledged_at = datetime.now(timezone.utc)
        self.db.commit()
        return alert

    def resolve(self, alert_id: str):
        """Mark an alert RESOLVED. Doctor/Admin-only action, enforced at the router."""
        alert = self.db.query(Alert).filter(
            Alert.id == uuid.UUID(alert_id)
        ).first()
        if not alert:
            return None
        alert.status = AlertStatus.RESOLVED
        self.db.commit()
        return alert