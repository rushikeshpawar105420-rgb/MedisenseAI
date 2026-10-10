from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.core.deps import get_current_user, require_role, require_patient_access
from app.db.models.patient import Patient
from app.repositories.alert_repo import AlertRepo
from app.schemas.alert import AlertResponse, AcknowledgeRequest
from typing import List

router = APIRouter()


@router.get("/", response_model=List[AlertResponse])
def list_open_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return AlertRepo(db).get_all_open()


@router.get("/patient/{patient_id}", response_model=List[AlertResponse])
def get_patient_alerts(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Patient = Depends(require_patient_access),
):
    return AlertRepo(db).get_by_patient(patient_id)


@router.patch("/{alert_id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert(
    alert_id: str,
    body: AcknowledgeRequest,
    db: Session = Depends(get_db),
    # Any clinical role may acknowledge (typically nurses on the floor);
    # doctors/admins are allowed too since they can also be first responders.
    current_user: User = Depends(get_current_user),
):
    alert = AlertRepo(db).acknowledge(alert_id, body.acknowledged_by)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/{alert_id}/resolve", response_model=AlertResponse)
def resolve_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    # Resolving (closing out) an alert is a clinical decision reserved for
    # doctors/admins, distinct from acknowledging it.
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
):
    alert = AlertRepo(db).resolve(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
