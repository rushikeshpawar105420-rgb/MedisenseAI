"""
Admin Dashboard Router
======================
Phase 3. Every route in this file is ADMIN-only via require_admin(), per
the Phase 2 authorization model — no patient-level filtering is applied
because ADMIN sees everything.

Covers:
  - Admit / Release patient (replaces CSV-only patient creation)
  - Doctor / Nurse account creation (extends scripts/create_admin.py)
  - Doctor↔Patient and Nurse↔Ward assignment management (Phase 1 tables)
  - Central visibility: all patients (any status), all staff, ward/bed
    allocation, system-wide alerts

Note on "documentation" in the Admit Patient request: this phase captures
it as the clinical diagnosis/admission-notes text on the Patient row
(`diagnosis`). File-attachment documents (the `patient_documents` table
already scaffolded in Phase 1) are a separate upload/storage concern for
a later phase and are not wired up here.

Prefix: /api/admin
"""

from __future__ import annotations

import os
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core import file_storage
from app.core.deps import require_admin
from app.core.report_generator import build_final_report
from app.db.base import get_db
from app.db.models.alert import Alert, AlertStatus
from app.db.models.patient import Patient, PatientStatus
from app.db.models.user import User, UserRole
from app.repositories.admin_repo import AdminRepo
from app.repositories.patient_document_repo import PatientDocumentRepo
from app.repositories.prediction_repo import _parse_uuid
from app.websocket.connection_manager import event_bus
from app.schemas.admin import (
    AdminAlertResponse,
    AdminPatientResponse,
    AdmitPatientRequest,
    AssignDoctorPatientRequest,
    AssignNurseWardRequest,
    CreateStaffRequest,
    DoctorAssignmentResponse,
    NurseAssignmentResponse,
    PatientDocumentResponse,
    ReleasePatientRequest,
    StaffResponse,
    WardAllocationResponse,
    WardPatientSummary,
)

router = APIRouter()

# Every route below requires ADMIN. Kept as one dependency object, mirroring
# the `_doctor_only` pattern in app/routers/doctor.py.
_admin_only = Depends(require_admin)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _doctor_assignment_to_response(row) -> DoctorAssignmentResponse:
    return DoctorAssignmentResponse(
        id=row.id,
        doctor_id=row.doctor_id,
        doctor_name=row.doctor.full_name if row.doctor else "Unknown",
        patient_id=row.patient_id,
        patient_name=row.patient.name if row.patient else "Unknown",
        assigned_at=row.assigned_at,
        unassigned_at=row.unassigned_at,
        is_active=row.is_active,
    )


def _nurse_assignment_to_response(row) -> NurseAssignmentResponse:
    return NurseAssignmentResponse(
        id=row.id,
        nurse_id=row.nurse_id,
        nurse_name=row.nurse.full_name if row.nurse else "Unknown",
        ward=row.ward,
        assigned_at=row.assigned_at,
        unassigned_at=row.unassigned_at,
        is_active=row.is_active,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Admit / Release Patient
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/patients/admit", response_model=AdminPatientResponse, status_code=201)
def admit_patient(
    body: AdmitPatientRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    """Creates a real Patient row (not CSV-seeded) with status ACTIVE."""

    try:
        patient = AdminRepo(db).admit_patient(body.model_dump(), admitted_by=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    event_bus.publish(
        {
            "event": "patient_status",
            "patient_id": str(patient.id),
            "recipient_role": None,
            "data": {
                "id": str(patient.id),
                "patient_code": patient.patient_code,
                "name": patient.name,
                "ward": patient.ward,
                "bed_number": patient.bed_number,
                "status": patient.status.value,
                "action": "admitted",
            },
        }
    )
    return patient


@router.post("/patients/{patient_id}/release", response_model=AdminPatientResponse)
def release_patient(
    patient_id: str,
    body: ReleasePatientRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    """Sets status to a non-ACTIVE value and released_by/released_at. Never deletes linked data."""
    patient = db.query(Patient).filter(Patient.id == _parse_uuid(patient_id)).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if patient.status != PatientStatus.ACTIVE:
        raise HTTPException(status_code=400, detail=f"Patient is already {patient.status.value}; cannot release again")

    patient = AdminRepo(db).release_patient(patient, PatientStatus(body.status.value), released_by=current_user.id)

    # Phase 7 — auto-generate the final report (predictions/alerts/
    # instructions) and file it as a patient_documents row, same as any
    # other attachment, so it's immediately downloadable.
    pdf_bytes, report_file_name = build_final_report(db, patient)
    report_file_path = file_storage.save_bytes(pdf_bytes, patient.id, report_file_name)
    report_doc = PatientDocumentRepo(db).create(
        {
            "patient_id": patient.id,
            "uploaded_by": current_user.id,
            "document_type": "FINAL_REPORT",
            "file_name": report_file_name,
            "file_path": report_file_path,
            "notes": f"Auto-generated on release ({body.status.value}).",
        }
    )
    # Transient attribute (not a Patient column) — carried through to the
    # response so the frontend can offer the report for download right away.
    patient.final_report_document_id = report_doc.id

    event_bus.publish(
        {
            "event": "patient_status",
            "patient_id": str(patient.id),
            "recipient_role": None,
            "data": {
                "id": str(patient.id),
                "patient_code": patient.patient_code,
                "name": patient.name,
                "ward": patient.ward,
                "bed_number": patient.bed_number,
                "status": patient.status.value,
                "action": "released",
            },
        }
    )
    return patient


# ─────────────────────────────────────────────────────────────────────────────
# Patient Documents (Phase 7)
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/patients/{patient_id}/documents",
    response_model=PatientDocumentResponse,
    status_code=201,
)
def upload_patient_document(
    patient_id: str,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    notes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    """
    Stores a documentation attachment (consent form, lab report, imaging,
    etc.) captured at admission or added later. Only the file reference is
    stored in patient_documents — the file itself lives on disk via
    app.core.file_storage, never as raw bytes in the database.
    """
    patient = db.query(Patient).filter(Patient.id == _parse_uuid(patient_id)).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    doc_type = (document_type or "").strip()
    if not doc_type:
        raise HTTPException(status_code=422, detail="document_type is required")

    file_path, original_name = file_storage.save_upload(file, patient.id)
    document = PatientDocumentRepo(db).create(
        {
            "patient_id": patient.id,
            "uploaded_by": current_user.id,
            "document_type": doc_type[:50],
            "file_name": original_name,
            "file_path": file_path,
            "notes": (notes or "").strip() or None,
        }
    )
    return document


@router.get(
    "/patients/{patient_id}/documents",
    response_model=List[PatientDocumentResponse],
)
def list_patient_documents(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    patient = db.query(Patient).filter(Patient.id == _parse_uuid(patient_id)).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return PatientDocumentRepo(db).get_by_patient(patient.id)


@router.get("/patients/{patient_id}/documents/{document_id}/download")
def download_patient_document(
    patient_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    document = PatientDocumentRepo(db).get_by_id(document_id)
    if not document or str(document.patient_id) != patient_id:
        raise HTTPException(status_code=404, detail="Document not found")
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=410, detail="Stored file is missing on disk")
    return FileResponse(
        document.file_path,
        filename=document.file_name,
        media_type="application/octet-stream",
    )


@router.get("/patients", response_model=List[AdminPatientResponse])
def list_all_patients(
    status: Optional[str] = Query(default=None, description="Filter by ACTIVE/DISCHARGED/DECEASED/TRANSFERRED. Omit for all."),
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    """
    Central visibility over every patient, any status — unlike
    GET /api/patients/, which only returns ACTIVE patients. This is how a
    released patient stays queryable in history after Release Patient.
    """
    status_filter = None
    if status:
        try:
            status_filter = PatientStatus(status.upper())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status '{status}'")
    patients = AdminRepo(db).list_all_patients(status_filter)

    # Phase 7 fix — attach the latest FINAL_REPORT document id (if any) to each
    # patient so the History table can show "Download Report" after a reload,
    # not only in the immediate release response.
    from app.db.models.patient_document import PatientDocument
    reports = (
        db.query(PatientDocument)
        .filter(PatientDocument.document_type == "FINAL_REPORT")
        .order_by(PatientDocument.uploaded_at.asc())
        .all()
    )
    latest_report_by_patient = {r.patient_id: r.id for r in reports}  # later rows overwrite earlier
    for p in patients:
        p.final_report_document_id = latest_report_by_patient.get(p.id)
    return patients


@router.get("/wards", response_model=List[WardAllocationResponse])
def ward_allocation(db: Session = Depends(get_db), current_user: User = _admin_only):
    """Ward/bed allocation for currently-ACTIVE patients only."""
    patients = AdminRepo(db).ward_allocation()
    by_ward: dict[str, list[Patient]] = {}
    for p in patients:
        by_ward.setdefault(p.ward, []).append(p)

    return [
        WardAllocationResponse(
            ward=ward,
            beds_occupied=len(plist),
            patients=[
                WardPatientSummary(id=p.id, patient_code=p.patient_code, name=p.name, bed_number=p.bed_number)
                for p in plist
            ],
        )
        for ward, plist in sorted(by_ward.items())
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Doctor / Nurse account management (extends scripts/create_admin.py)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/doctors", response_model=List[StaffResponse])
def list_doctors(db: Session = Depends(get_db), current_user: User = _admin_only):
    return AdminRepo(db).list_staff(UserRole.DOCTOR)


@router.post("/doctors", response_model=StaffResponse, status_code=201)
def create_doctor(
    body: CreateStaffRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    try:
        user = AdminRepo(db).create_staff(body.email, body.full_name, body.password, UserRole.DOCTOR)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return user


@router.get("/nurses", response_model=List[StaffResponse])
def list_nurses(db: Session = Depends(get_db), current_user: User = _admin_only):
    return AdminRepo(db).list_staff(UserRole.NURSE)


@router.post("/nurses", response_model=StaffResponse, status_code=201)
def create_nurse(
    body: CreateStaffRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    try:
        user = AdminRepo(db).create_staff(body.email, body.full_name, body.password, UserRole.NURSE, ward=body.ward)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    # If a ward was given at creation time, also open the managed assignment
    # row that Phase 1's authorization model actually checks (User.ward is
    # legacy display-only at this point).
    if body.ward:
        AdminRepo(db).assign_nurse_ward(user.id, body.ward)
    return user


# ─────────────────────────────────────────────────────────────────────────────
# Doctor ↔ Patient assignments
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/assignments/doctor-patient", response_model=List[DoctorAssignmentResponse])
def list_doctor_assignments(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    rows = AdminRepo(db).list_doctor_assignments(active_only)
    return [_doctor_assignment_to_response(r) for r in rows]


@router.post("/assignments/doctor-patient", response_model=DoctorAssignmentResponse, status_code=201)
def assign_doctor_to_patient(
    body: AssignDoctorPatientRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    doctor = db.query(User).filter(User.id == body.doctor_id, User.role == UserRole.DOCTOR).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    patient = db.query(Patient).filter(Patient.id == body.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    row = AdminRepo(db).assign_doctor_patient(body.doctor_id, body.patient_id)
    return _doctor_assignment_to_response(row)


@router.delete("/assignments/doctor-patient/{assignment_id}", response_model=DoctorAssignmentResponse)
def unassign_doctor_from_patient(
    assignment_id: str,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    row = AdminRepo(db).unassign_doctor_patient(_parse_uuid(assignment_id))
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return _doctor_assignment_to_response(row)


# ─────────────────────────────────────────────────────────────────────────────
# Nurse ↔ Ward assignments
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/assignments/nurse-ward", response_model=List[NurseAssignmentResponse])
def list_nurse_assignments(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    rows = AdminRepo(db).list_nurse_assignments(active_only)
    return [_nurse_assignment_to_response(r) for r in rows]


@router.post("/assignments/nurse-ward", response_model=NurseAssignmentResponse, status_code=201)
def assign_nurse_to_ward(
    body: AssignNurseWardRequest,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    nurse = db.query(User).filter(User.id == body.nurse_id, User.role == UserRole.NURSE).first()
    if not nurse:
        raise HTTPException(status_code=404, detail="Nurse not found")

    row = AdminRepo(db).assign_nurse_ward(body.nurse_id, body.ward)
    return _nurse_assignment_to_response(row)


@router.delete("/assignments/nurse-ward/{assignment_id}", response_model=NurseAssignmentResponse)
def unassign_nurse_from_ward(
    assignment_id: str,
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    row = AdminRepo(db).unassign_nurse_ward(_parse_uuid(assignment_id))
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return _nurse_assignment_to_response(row)


# ─────────────────────────────────────────────────────────────────────────────
# System-wide alerts (central visibility)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/alerts", response_model=List[AdminAlertResponse])
def list_all_alerts(
    status: Optional[str] = Query(default=None, description="Filter by OPEN/ACKNOWLEDGED/RESOLVED. Omit for all."),
    db: Session = Depends(get_db),
    current_user: User = _admin_only,
):
    q = db.query(Alert)
    if status:
        try:
            status_enum = AlertStatus(status.upper())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status '{status}'")
        q = q.filter(Alert.status == status_enum)

    alerts = q.order_by(Alert.created_at.desc()).all()
    result: List[AdminAlertResponse] = []
    for alert in alerts:
        patient = db.query(Patient).filter(Patient.id == alert.patient_id).first()
        result.append(
            AdminAlertResponse(
                id=alert.id,
                patient_id=alert.patient_id,
                patient_name=patient.name if patient else "Unknown",
                bed_number=patient.bed_number if patient else "—",
                alert_type=alert.alert_type,
                severity=alert.severity,
                message=alert.message,
                status=alert.status,
                acknowledged_by=alert.acknowledged_by,
                acknowledged_at=alert.acknowledged_at,
                created_at=alert.created_at,
            )
        )
    return result