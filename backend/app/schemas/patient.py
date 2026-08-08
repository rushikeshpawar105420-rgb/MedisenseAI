from typing import Optional
import uuid
from pydantic import BaseModel, field_serializer
from datetime import datetime, timezone

class PatientBase(BaseModel):
    patient_code: str
    name: str
    age: int
    gender: str
    ward: str
    bed_number: str
    diagnosis: Optional[str] = None

class PatientCreate(PatientBase):
    pass

class PatientResponse(PatientBase):
    id: uuid.UUID
    status: str
    admitted_at: datetime
    created_at: datetime

    @field_serializer('admitted_at', 'created_at')
    def serialize_dt(self, dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat().replace('+00:00', 'Z')

    class Config:
        from_attributes = True