"""
Nurse Dashboard Pydantic Schemas
=================================
Phase 5. Mirrors the pattern established in app/schemas/doctor.py (Phase 4).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, field_serializer, field_validator


def _serialize_dt(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


# ─────────────────────────────────────────────────────────────────────────────
# Patient List Row  (GET /api/nurse/patients)
# ─────────────────────────────────────────────────────────────────────────────

class NursePatientListItem(BaseModel):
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

    current_risk_score: Optional[float] = None   # 0-100
    current_risk_level: Optional[str] = None      # LOW / MEDIUM / HIGH / CRITICAL
    avg_risk_24h: Optional[float] = None           # 0-100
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
# Instruction Inbox  (GET /api/nurse/instructions)
# ─────────────────────────────────────────────────────────────────────────────

class NurseInstructionResponse(BaseModel):
    id: uuid.UUID
    sender_id: Optional[uuid.UUID] = None
    sender_name: Optional[str] = None
    recipient_role: Optional[str] = None
    patient_id: Optional[uuid.UUID] = None
    patient_name: Optional[str] = None
    message: str
    read_at: Optional[datetime] = None
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    @field_serializer("read_at")
    def serialize_read_at(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Send Message  (POST /api/nurse/instructions)
# ─────────────────────────────────────────────────────────────────────────────

class NurseInstructionCreateRequest(BaseModel):
    message: str
    recipient_role: str            # "DOCTOR" or "ADMIN"
    patient_id: Optional[uuid.UUID] = None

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
        if v not in ("DOCTOR", "ADMIN"):
            raise ValueError("recipient_role must be DOCTOR or ADMIN")
        return v