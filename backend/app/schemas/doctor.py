"""
Doctor Dashboard Pydantic Schemas
==================================
All schemas are read-only (no create / update models needed for the doctor role).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, field_serializer


def _serialize_dt(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


# ─────────────────────────────────────────────────────────────────────────────
# Patient List Row  (GET /api/doctor/patients)
# ─────────────────────────────────────────────────────────────────────────────

class DoctorPatientListItem(BaseModel):
    id: uuid.UUID
    patient_code: str
    name: str
    age: int
    gender: str
    ward: str
    bed_number: str
    diagnosis: Optional[str] = None
    status: str
    admitted_at: datetime

    # Enriched from predictions
    current_risk_score: Optional[float] = None   # 0-100
    current_risk_level: Optional[str] = None     # LOW / MEDIUM / HIGH / CRITICAL
    avg_risk_24h: Optional[float] = None          # 0-100
    last_updated: Optional[datetime] = None

    @field_serializer("admitted_at")
    def serialize_admitted_at(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    @field_serializer("last_updated")
    def serialize_last_updated(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Patient Detail  (GET /api/doctor/patient/{id})
# ─────────────────────────────────────────────────────────────────────────────

class DoctorPatientDetailResponse(BaseModel):
    id: uuid.UUID
    patient_code: str
    name: str
    age: int
    gender: str
    ward: str
    bed_number: str
    diagnosis: Optional[str] = None
    status: str
    admitted_at: datetime

    current_risk_score: Optional[float] = None
    current_risk_level: Optional[str] = None
    avg_risk_24h: Optional[float] = None
    last_updated: Optional[datetime] = None

    @field_serializer("admitted_at")
    def serialize_admitted_at(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    @field_serializer("last_updated")
    def serialize_last_updated(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Risk Timeline Point  (GET /api/doctor/patient/{id}/timeline)
# ─────────────────────────────────────────────────────────────────────────────

class DoctorTimelinePoint(BaseModel):
    time: str
    probability: float
    risk_level: str


# ─────────────────────────────────────────────────────────────────────────────
# Alert  (GET /api/doctor/alerts)
# ─────────────────────────────────────────────────────────────────────────────

class DoctorAlertResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    bed_number: str
    alert_type: str
    severity: str
    message: str
    status: str
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    @field_serializer("acknowledged_at")
    def serialize_acknowledged_at(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True

from pydantic import field_validator  # noqa: E402

class InstructionCreateRequest(BaseModel):
    message: str
    recipient_role: str  # "NURSE" or "ADMIN" — doctors cannot address other doctors

    @field_validator("message")
    @classmethod
    def _message_not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("message cannot be blank")
        if len(v) > 1000:
            raise ValueError("message must be 1000 characters or fewer")
        return v.strip()

    @field_validator("recipient_role")
    @classmethod
    def _valid_recipient_role(cls, v: str) -> str:
        v = (v or "").upper().strip()
        if v not in ("NURSE", "ADMIN"):
            raise ValueError("recipient_role must be NURSE or ADMIN")
        return v


class InstructionResponse(BaseModel):
    id: uuid.UUID
    sender_id: Optional[uuid.UUID] = None
    recipient_role: Optional[str] = None
    patient_id: Optional[uuid.UUID] = None
    message: str
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Appointments  (GET /api/doctor/appointments)
# ─────────────────────────────────────────────────────────────────────────────

class AppointmentResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    bed_number: str
    date: str   # ISO date (YYYY-MM-DD)
    time: str   # HH:MM
    status: str

    class Config:
        from_attributes = True