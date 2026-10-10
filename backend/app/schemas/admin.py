"""
Admin Dashboard Pydantic Schemas
================================
Phase 3. Mirrors the pattern in app/schemas/doctor.py: one file per
dashboard, request models for the actions Admin can take (admit/release
patients, create staff, manage assignments) and response models for the
central-visibility views.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr, field_serializer, field_validator


def _serialize_dt(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


# ─────────────────────────────────────────────────────────────────────────────
# Admit / Release Patient
# ─────────────────────────────────────────────────────────────────────────────

class AdmitPatientRequest(BaseModel):
    # Identity
    name: str
    age: int
    gender: str
    # Ward / bed
    ward: str
    bed_number: str
    # Documentation — clinical diagnosis/admission notes captured at intake.
    # (File-attachment documents via the patient_documents table are a
    # separate, later concern — see the note in the admin router.)
    diagnosis: Optional[str] = None
    # Optional — auto-generated (PT-XXXXXXXX) if omitted.
    patient_code: Optional[str] = None

    @field_validator("name", "gender", "ward", "bed_number")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must not be blank")
        return v.strip()

    @field_validator("age")
    @classmethod
    def _valid_age(cls, v: int) -> int:
        if v <= 0 or v > 130:
            raise ValueError("age must be between 1 and 130")
        return v


class ReleaseStatus(str, Enum):
    """Deliberately excludes ACTIVE — release always moves a patient OFF active."""
    DISCHARGED = "DISCHARGED"
    DECEASED = "DECEASED"
    TRANSFERRED = "TRANSFERRED"


class ReleasePatientRequest(BaseModel):
    status: ReleaseStatus = ReleaseStatus.DISCHARGED


class AdminPatientResponse(BaseModel):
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
    admitted_by: Optional[uuid.UUID] = None
    released_by: Optional[uuid.UUID] = None
    released_at: Optional[datetime] = None
    created_at: datetime
    # Phase 7 — set only in the Release Patient response, pointing at the
    # auto-generated final report (a patient_documents row). Not a Patient
    # column; populated as a transient attribute by the router.
    final_report_document_id: Optional[uuid.UUID] = None

    @field_serializer("admitted_at", "released_at", "created_at")
    def _ser(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Patient Documents (Phase 7)
# ─────────────────────────────────────────────────────────────────────────────

class PatientDocumentResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    uploaded_by: Optional[uuid.UUID] = None
    document_type: str
    file_name: str
    notes: Optional[str] = None
    uploaded_at: datetime

    # file_path is deliberately NOT exposed here — download goes through
    # the dedicated /documents/{id}/download endpoint instead of handing
    # the server's filesystem path to the browser.

    @field_serializer("uploaded_at")
    def _ser_uploaded(self, dt: datetime) -> str:
        return _serialize_dt(dt)  # type: ignore[return-value]

    class Config:
        from_attributes = True


class WardPatientSummary(BaseModel):
    id: uuid.UUID
    patient_code: str
    name: str
    bed_number: str

    class Config:
        from_attributes = True


class WardAllocationResponse(BaseModel):
    ward: str
    beds_occupied: int
    patients: List[WardPatientSummary]


# ─────────────────────────────────────────────────────────────────────────────
# Doctor / Nurse account management (extends scripts/create_admin.py)
# ─────────────────────────────────────────────────────────────────────────────

class CreateStaffRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    # Only meaningful for nurse creation; ignored by the doctor endpoint.
    # If provided, an initial active NurseWardAssignment row is also created.
    ward: Optional[str] = None

    @field_validator("full_name")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must not be blank")
        return v.strip()

    @field_validator("password")
    @classmethod
    def _min_len(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        return v


class StaffResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    ward: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────────────────────
# Assignment management
# ─────────────────────────────────────────────────────────────────────────────

class AssignDoctorPatientRequest(BaseModel):
    doctor_id: uuid.UUID
    patient_id: uuid.UUID


class DoctorAssignmentResponse(BaseModel):
    id: uuid.UUID
    doctor_id: uuid.UUID
    doctor_name: str
    patient_id: uuid.UUID
    patient_name: str
    assigned_at: datetime
    unassigned_at: Optional[datetime] = None
    is_active: bool

    @field_serializer("assigned_at", "unassigned_at")
    def _ser(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)


class AssignNurseWardRequest(BaseModel):
    nurse_id: uuid.UUID
    ward: str

    @field_validator("ward")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must not be blank")
        return v.strip()


class NurseAssignmentResponse(BaseModel):
    id: uuid.UUID
    nurse_id: uuid.UUID
    nurse_name: str
    ward: str
    assigned_at: datetime
    unassigned_at: Optional[datetime] = None
    is_active: bool

    @field_serializer("assigned_at", "unassigned_at")
    def _ser(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)


# ─────────────────────────────────────────────────────────────────────────────
# System-wide alerts (central visibility)
# ─────────────────────────────────────────────────────────────────────────────

class AdminAlertResponse(BaseModel):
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

    @field_serializer("created_at", "acknowledged_at")
    def _ser(self, dt: Optional[datetime]) -> Optional[str]:
        return _serialize_dt(dt)

    class Config:
        from_attributes = True