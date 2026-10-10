import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.db.models.patient_document import PatientDocument


class PatientDocumentRepo:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: dict) -> PatientDocument:
        document = PatientDocument(**data)
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def get_by_patient(self, patient_id) -> List[PatientDocument]:
        if isinstance(patient_id, str):
            patient_id = uuid.UUID(patient_id)
        return (
            self.db.query(PatientDocument)
            .filter(PatientDocument.patient_id == patient_id)
            .order_by(PatientDocument.uploaded_at.desc())
            .all()
        )

    def get_by_id(self, document_id) -> Optional[PatientDocument]:
        if isinstance(document_id, str):
            document_id = uuid.UUID(document_id)
        return self.db.query(PatientDocument).filter(PatientDocument.id == document_id).first()