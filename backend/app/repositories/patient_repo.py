from sqlalchemy.orm import Session
from app.db.models.patient import Patient, PatientStatus
import uuid

class PatientRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_all_active(self):
        return self.db.query(Patient).filter(
            Patient.status == PatientStatus.ACTIVE
        ).all()

    def get_by_id(self, patient_id: str):
        return self.db.query(Patient).filter(
            Patient.id == uuid.UUID(patient_id)
        ).first()

    def create(self, data: dict) -> Patient:
        patient = Patient(**data)
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return patient

    def get_all(self):
        return self.db.query(Patient).all()