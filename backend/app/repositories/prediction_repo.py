from sqlalchemy.orm import Session
from app.db.models.prediction import Prediction
import uuid
from fastapi import HTTPException

def _parse_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(
            status_code=400,
            detail=f"'{value}' is not a valid UUID. Remove any angle brackets or extra characters from the URL."
        )

class PredictionRepo:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: dict) -> Prediction:
        pred = Prediction(**data)
        self.db.add(pred)
        self.db.commit()
        self.db.refresh(pred)
        return pred

    def get_latest_by_patient(self, patient_id: str):
        return (
            self.db.query(Prediction)
            .filter(Prediction.patient_id == _parse_uuid(patient_id))
            .order_by(Prediction.predicted_at.desc())
            .first()
        )

    def get_history(self, patient_id: str, limit: int = 50):
        return (
            self.db.query(Prediction)
            .filter(Prediction.patient_id == _parse_uuid(patient_id))
            .order_by(Prediction.predicted_at.desc())
            .limit(limit)
            .all()
        )

    def get_by_id(self, prediction_id: str):
        return self.db.query(Prediction).filter(
            Prediction.id == _parse_uuid(prediction_id)
        ).first()