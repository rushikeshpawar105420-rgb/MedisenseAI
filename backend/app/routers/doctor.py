"""
Doctor Dashboard Router
=======================
Read-only endpoints for the Doctor role.
All data is sourced from existing patient / prediction / alert tables —
no duplicate tables, no duplicate business logic.

Prefix: /api/doctor
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models.alert import Alert, AlertStatus
from app.db.models.patient import Patient, PatientStatus
from app.db.models.prediction import Prediction
from app.db.models.user import User, UserRole
from app.repositories.alert_repo import AlertRepo
from app.repositories.appointment_repo import AppointmentRepo
from app.repositories.instruction_repo import InstructionRepo
from app.repositories.patient_repo import PatientRepo
from app.repositories.prediction_repo import PredictionRepo, _parse_uuid
from app.schemas.doctor import (
    DoctorAlertResponse,
    DoctorPatientDetailResponse,
    DoctorPatientListItem,
    DoctorTimelinePoint,
)
from app.schemas.doctor import (
    AppointmentResponse,
    DoctorAlertResponse,
    DoctorPatientDetailResponse,
    DoctorPatientListItem,
    DoctorTimelinePoint,
    InstructionCreateRequest,
    InstructionResponse,
)
from app.core.clinical_features import enrich_top_features
from app.core.deps import require_role, require_patient_access, get_visible_patients
from app.core.security import decode_access_token, JWTError
from app.repositories.user_repo import UserRepo
from app.websocket.connection_manager import ConnectionManager, event_bus

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter()

# Every REST endpoint below is DOCTOR/ADMIN only. Kept as a single dependency
# object so it's applied consistently across all routes in this file.
_doctor_only = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN))

# Shared WebSocket manager (singleton)
ws_manager = ConnectionManager()


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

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
# GET /api/doctor/patients
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patients", response_model=List[DoctorPatientListItem])
def list_doctor_patients(db: Session = Depends(get_db), current_user: User = _doctor_only):
    """
    Returns all active patients sorted by current risk score DESC, filtered
    to patients assigned to this doctor (ADMIN sees all).
    Each row includes the current risk, 24-hr average, bed number, and last
    updated timestamp — all computed from existing prediction records.
    """
    patients = PatientRepo(db).get_all_active()
    patients = get_visible_patients(patients, current_user, db)

    rows: List[DoctorPatientListItem] = []
    for patient in patients:
        latest = PredictionRepo(db).get_latest_by_patient(str(patient.id))
        avg = _avg_risk_24h(db, patient.id)

        rows.append(
            DoctorPatientListItem(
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

    # Sort by current_risk_score DESC (None values go last)
    rows.sort(
        key=lambda r: r.current_risk_score if r.current_risk_score is not None else -1,
        reverse=True,
    )
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/patient/{id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patient/{patient_id}", response_model=DoctorPatientDetailResponse)
def get_doctor_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    _: User = _doctor_only,
    __: Patient = Depends(require_patient_access),
):
    """Full patient summary with latest prediction for the detail page header."""
    pid = _parse_uuid(patient_id)
    patient = db.query(Patient).filter(Patient.id == pid).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    latest = PredictionRepo(db).get_latest_by_patient(patient_id)

    return DoctorPatientDetailResponse(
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
        avg_risk_24h=_avg_risk_24h(db, patient.id),
        last_updated=latest.predicted_at if latest else None,
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/patient/{id}/timeline
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patient/{patient_id}/timeline", response_model=List[DoctorTimelinePoint])
def get_doctor_timeline(
    patient_id: str,
    db: Session = Depends(get_db),
    _: User = _doctor_only,
    __: Patient = Depends(require_patient_access),
):
    """Risk timeline — delegates to existing PredictionRepo.get_history."""
    history = PredictionRepo(db).get_history(patient_id, limit=50)
    return [
        DoctorTimelinePoint(
            time=p.predicted_at.isoformat(),
            probability=round(p.sepsis_probability, 3),
            risk_level=p.risk_level,
        )
        for p in reversed(history)
    ]


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/patient/{id}/report
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patient/{patient_id}/report")
def get_doctor_report(
    patient_id: str,
    db: Session = Depends(get_db),
    _: User = _doctor_only,
    __: Patient = Depends(require_patient_access),
):
    """
    24-hour clinical report — reuses the same logic as /api/predictions/24hr-report.
    No duplication: we call the existing router function via an internal import.
    """
    from app.routers.predictions import get_24hr_report  # noqa: PLC0415
    return get_24hr_report(patient_id, db)


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/patient/{id}/factors
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/patient/{patient_id}/factors")
def get_doctor_factors(
    patient_id: str,
    db: Session = Depends(get_db),
    _: User = _doctor_only,
    __: Patient = Depends(require_patient_access),
):
    """
    AI / SHAP contributing factors for the latest prediction.
    Sorted by absolute shap_impact DESC.
    """
    latest = PredictionRepo(db).get_latest_by_patient(patient_id)
    if not latest:
        raise HTTPException(status_code=404, detail="No predictions found")

    features = enrich_top_features(latest.top_features) or []
    # Sort by magnitude
    features_sorted = sorted(
        features, key=lambda f: abs(f.get("shap_impact", 0)), reverse=True
    )

    return {
        "prediction_id": str(latest.id),
        "sepsis_probability": latest.sepsis_probability,
        "risk_level": latest.risk_level,
        "predicted_at": latest.predicted_at.isoformat(),
        "top_features": features_sorted,
    }


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/alerts
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/alerts", response_model=List[DoctorAlertResponse])
def get_doctor_alerts(db: Session = Depends(get_db), _: User = _doctor_only):
    """All open alerts with patient name and bed number for the notification system."""
    alerts = AlertRepo(db).get_all_open()
    result: List[DoctorAlertResponse] = []
    for alert in alerts:
        patient = db.query(Patient).filter(Patient.id == alert.patient_id).first()
        result.append(
            DoctorAlertResponse(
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
    # Most recent first
    result.sort(key=lambda a: a.created_at, reverse=True)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket  /api/doctor/ws/alerts
# ─────────────────────────────────────────────────────────────────────────────

@router.websocket("/ws/alerts")
async def doctor_alerts_ws(websocket: WebSocket, token: str | None = None, db: Session = Depends(get_db)):
    """
    Real-time alert stream for the Doctor Dashboard.

    Protocol:
      • On connect  → send snapshot of all current OPEN alerts.
      • Every 10 s  → check for new HIGH / CRITICAL alerts since last ping;
                      push them individually so the client can toast/badge.
      • Client may send {"action": "acknowledge", "alert_id": "..."}
        but the server ignores writes (read-only role).

    Auth: browsers cannot set custom headers on a WebSocket handshake, so the
    JWT is passed as a `?token=` query param instead of an Authorization
    header. The frontend appends the token when opening the socket.
    """
    import asyncio, json

    if not token:
        await websocket.close(code=4401)
        return
    try:
        payload = decode_access_token(token)
        user = UserRepo(db).get_by_id(payload.get("sub"))
    except JWTError:
        user = None
    if not user or not user.is_active or user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        await websocket.close(code=4403)
        return

    await ws_manager.connect(websocket)
    last_check = _utcnow()

    try:
        # Initial snapshot
        open_alerts = AlertRepo(db).get_all_open()
        snapshot = [
            {
                "event": "snapshot",
                "alerts": [
                    {
                        "id": str(a.id),
                        "patient_id": str(a.patient_id),
                        "patient_name": (
                            db.query(Patient.name)
                            .filter(Patient.id == a.patient_id)
                            .scalar()
                            or "Unknown"
                        ),
                        "bed_number": (
                            db.query(Patient.bed_number)
                            .filter(Patient.id == a.patient_id)
                            .scalar()
                            or "—"
                        ),
                        "severity": a.severity,
                        "message": a.message,
                        "alert_type": a.alert_type,
                        "created_at": a.created_at.isoformat(),
                    }
                    for a in open_alerts
                ],
            }
        ]
        await websocket.send_text(json.dumps(snapshot[0]))

        while True:
            await asyncio.sleep(10)  # push window every 10 s

            now = _utcnow()
            # New HIGH / CRITICAL alerts since last check
            new_alerts = (
                db.query(Alert)
                .filter(
                    Alert.status == AlertStatus.OPEN,
                    Alert.severity.in_(["HIGH", "CRITICAL"]),
                    Alert.created_at > last_check,
                )
                .order_by(Alert.created_at.asc())
                .all()
            )

            for a in new_alerts:
                patient = (
                    db.query(Patient).filter(Patient.id == a.patient_id).first()
                )
                payload = {
                    "event": "new_alert",
                    "alert": {
                        "id": str(a.id),
                        "patient_id": str(a.patient_id),
                        "patient_name": patient.name if patient else "Unknown",
                        "bed_number": patient.bed_number if patient else "—",
                        "severity": a.severity,
                        "message": a.message,
                        "alert_type": a.alert_type,
                        "created_at": a.created_at.isoformat(),
                    },
                }
                await websocket.send_text(json.dumps(payload))

            last_check = now
            db.expire_all()  # refresh SQLAlchemy cache for next iteration

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

# ─────────────────────────────────────────────────────────────────────────────
# POST /api/doctor/patient/{id}/instruction
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/patient/{patient_id}/instruction",
    response_model=InstructionResponse,
    status_code=201,
)
def create_patient_instruction(
    patient_id: str,
    payload: InstructionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = _doctor_only,
    __: Patient = Depends(require_patient_access),
):
    """
    Doctor sends a patient-specific instruction to nursing/admin staff.
    Reuses the existing `instructions` table (Phase 1) with patient_id set.
    require_patient_access() ensures the doctor can only message about a
    patient they are actually assigned to — same guard used by the
    existing detail/timeline/report/factors routes.
    """

    pid = _parse_uuid(patient_id)
    instruction = InstructionRepo(db).create(
        {
            "sender_id": current_user.id,
            "recipient_role": payload.recipient_role,
            "patient_id": pid,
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
    return instruction


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/doctor/broadcast
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/broadcast", response_model=InstructionResponse, status_code=201)
def create_broadcast_message(
    payload: InstructionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = _doctor_only,
):
    """
    Dashboard-level broadcast — same `instructions` table, patient_id left
    null so it is not tied to any one patient.
    """

    instruction = InstructionRepo(db).create(
        {
            "sender_id": current_user.id,
            "recipient_role": payload.recipient_role,
            "patient_id": None,
            "message": payload.message,
        }
    )
    event_bus.publish(
        {
            "event": "instruction",
            "patient_id": None,
            "recipient_role": instruction.recipient_role,
            "data": {
                "id": str(instruction.id),
                "sender_id": str(instruction.sender_id) if instruction.sender_id else None,
                "message": instruction.message,
                "created_at": instruction.created_at.isoformat(),
            },
        }
    )
    return instruction


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/doctor/appointments
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/appointments", response_model=List[AppointmentResponse])
def get_doctor_appointments(
    db: Session = Depends(get_db), current_user: User = _doctor_only
):
    """
    Read-only — the doctor's own booked appointments (Phase 1 `appointments`
    table). No create/edit here; Admin manages appointments in a later phase.
    """
    rows = AppointmentRepo(db).get_by_doctor(current_user.id)
    result: List[AppointmentResponse] = []
    for a in rows:
        patient = db.query(Patient).filter(Patient.id == a.patient_id).first()
        result.append(
            AppointmentResponse(
                id=a.id,
                patient_id=a.patient_id,
                patient_name=patient.name if patient else "Unknown",
                bed_number=patient.bed_number if patient else "—",
                date=a.date.isoformat(),
                time=a.time.strftime("%H:%M"),
                status=a.status,
            )
        )
    return result