
import uuid
from pydantic import BaseModel, field_serializer
from datetime import datetime, timezone
from typing import Optional

class AlertResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    alert_type: str
    severity: str
    message: str
    status: str
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    created_at: datetime

    @field_serializer('created_at')
    def serialize_created_at(self, dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat().replace('+00:00', 'Z')

    @field_serializer('acknowledged_at')
    def serialize_acknowledged_at(self, dt: Optional[datetime]) -> Optional[str]:
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat().replace('+00:00', 'Z')

    class Config:
        from_attributes = True

class AcknowledgeRequest(BaseModel):
    acknowledged_by: str