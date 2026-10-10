"""
Nurse Dashboard Router
=======================
Phase 5. Ward-scoped patient list + two-way instruction messaging for the
Nurse role, following the conventions established in app/routers/doctor.py
(Phase 4).

Prefix: /api/nurse
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models.instruction import Instruction
from app.db.models.prediction import Prediction
from app.db.models.user import User, UserRole
from app.core.deps import require_role, get_visible_patients
from app.repositories.instruction_repo import InstructionRepo
from app.repositories.patient_repo import PatientRepo
from app.repositories.prediction_repo import PredictionRepo, _parse_uuid
from app.schemas.nurse import (
    NurseInstructionCreateRequest,
    NurseInstructionResponse,
    NursePatientListItem,
)
from app.websocket.connection_manager import event_bus

router = APIRouter()

# Every REST endpoint below is NURSE/ADMIN only — same pattern as
# `_doctor_only` in app/routers/doctor.py.
_nurse_only = Depends(require_role(UserRole.NURSE, UserRole.ADMIN))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _avg_risk_24h(db: Session, patient_id: uuid.UUID) -> Optional[float]:
    """Return average sepsis_probability over last 24 hours (0-100 scale)."""
    since = _utcnow() - timedelta(hours=24)
    result = (
        db.query(func.avg(Prediction.sepsis_probability))
        .filter(
            Prediction.patient_id == patient_id,
            Prediction.predicted_at >= since,
        )
        .scalar()
    )
    return round(result * 100, 1) if result is not None else None


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/nurse/patients
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patients", response_model=List[NursePatientListItem])
def list_nurse_patients(db: Session = Depends(get_db), current_user: User = _nurse_only):
    """
    Active patients scoped to this nurse's ward assignments
    (nurse_ward_assignments, via get_visible_patients — the same Phase 2
    authorization already enforced by require_patient_access), sorted by
    current risk score DESC. ADMIN sees all.

    Note: the existing shared GET /api/patients/ endpoint already applies
    the same ward-scoping via get_visible_patients(), but its PatientResponse
    schema carries no risk data and returns patients in unsorted DB order.
    This endpoint adds the risk enrichment + highest-risk-first sort the
    Nurse Dashboard needs, mirroring /api/doctor/patients from Phase 4.
    """
    patients = PatientRepo(db).get_all_active()
    patients = get_visible_patients(patients, current_user, db)

    rows: List[NursePatientListItem] = []
    for patient in patients:
        latest = PredictionRepo(db).get_latest_by_patient(str(patient.id))
        avg = _avg_risk_24h(db, patient.id)
        rows.append(
            NursePatientListItem(
                id=patient.id,
                patient_code=patient.patient_code,
                name=patient.name,
                age=patient.age,
                gender=patient.gender,
                ward=patient.ward,
                bed_number=patient.bed_number,
                diagnosis=patient.diagnosis,
                status=patient.status,
                admitted_at=patient.admitted_at,
                current_risk_score=(
                    round(latest.sepsis_probability * 100, 1) if latest else None
                ),
                current_risk_level=latest.risk_level if latest else None,
                avg_risk_24h=avg,
                last_updated=latest.predicted_at if latest else None,
            )
        )

    rows.sort(
        key=lambda r: r.current_risk_score if r.current_risk_score is not None else -1,
        reverse=True,
    )
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Instruction visibility helpers
# ─────────────────────────────────────────────────────────────────────────────

def _visible_patient_ids(db: Session, current_user: User) -> set:
    patients = PatientRepo(db).get_all_active()
    patients = get_visible_patients(patients, current_user, db)
    return {p.id for p in patients}


def _to_inbox_response(instruction: Instruction) -> NurseInstructionResponse:
    return NurseInstructionResponse(
        id=instruction.id,
        sender_id=instruction.sender_id,
        sender_name=instruction.sender.full_name if instruction.sender else None,
        recipient_role=instruction.recipient_role,
        patient_id=instruction.patient_id,
        patient_name=instruction.patient.name if instruction.patient else None,
        message=instruction.message,
        read_at=instruction.read_at,
        created_at=instruction.created_at,
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/nurse/instructions
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/instructions", response_model=List[NurseInstructionResponse])
def get_nurse_instructions(db: Session = Depends(get_db), current_user: User = _nurse_only):
    """
    Instruction inbox: messages addressed to the NURSE role — either a
    dashboard-level broadcast (patient_id is null) or a patient-specific
    instruction from a doctor, restricted to patients within this nurse's
    ward assignment. Most recent first.
    """
    visible_ids = _visible_patient_ids(db, current_user)
    rows = InstructionRepo(db).get_by_recipient_role(UserRole.NURSE.value)
    inbox = [r for r in rows if r.patient_id is None or r.patient_id in visible_ids]
    return [_to_inbox_response(r) for r in inbox]


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /api/nurse/instructions/{id}/read
# ─────────────────────────────────────────────────────────────────────────────

@router.patch("/instructions/{instruction_id}/read", response_model=NurseInstructionResponse)
def mark_instruction_read(
    instruction_id: str,
    db: Session = Depends(get_db),
    current_user: User = _nurse_only,
):
    """
    Marks an instruction as read (sets read_at) — only for instructions
    actually addressed to this nurse (same visibility rule as the inbox),
    so a nurse cannot mark-read instructions outside her ward.
    """
    iid = _parse_uuid(instruction_id)
    instruction = db.query(Instruction).filter(Instruction.id == iid).first()
    if not instruction:
        raise HTTPException(status_code=404, detail="Instruction not found")

    visible_ids = _visible_patient_ids(db, current_user)
    is_addressed_to_nurse = (
        instruction.recipient_role == UserRole.NURSE.value
        and (instruction.patient_id is None or instruction.patient_id in visible_ids)
    )
    if not is_addressed_to_nurse:
        raise HTTPException(status_code=403, detail="Not authorized for this instruction")

    updated = InstructionRepo(db).mark_read(instruction.id)
    return _to_inbox_response(updated)


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/nurse/instructions
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/instructions", response_model=NurseInstructionResponse, status_code=201)
def send_nurse_instruction(
    payload: NurseInstructionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = _nurse_only,
):
    """Nurse sends a message to a doctor or admin. Same `instructions`
    table used by the doctor-side endpoints (Phase 4)."""
    instruction = InstructionRepo(db).create(
        {
            "sender_id": current_user.id,
            "recipient_role": payload.recipient_role,
            "patient_id": payload.patient_id,
            "message": payload.message,
        }
    )
    event_bus.publish(
        {
            "event": "instruction",
            "patient_id": str(instruction.patient_id) if instruction.patient_id else None,
            "recipient_role": instruction.recipient_role,
            "data": {
                "id": str(instruction.id),
                "sender_id": str(instruction.sender_id) if instruction.sender_id else None,
                "message": instruction.message,
                "created_at": instruction.created_at.isoformat(),
            },
        }
    )
    return _to_inbox_response(instruction)