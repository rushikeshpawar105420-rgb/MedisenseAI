from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.db.models.patient import Patient
from app.core.deps import get_current_user, require_patient_access, get_visible_patients
from app.repositories.patient_repo import PatientRepo
from app.schemas.patient import PatientResponse
from typing import List

router = APIRouter()


@router.get("/", response_model=List[PatientResponse])
def list_patients(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patients = PatientRepo(db).get_all_active()
    patients = get_visible_patients(patients, current_user, db)
    return patients


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient: Patient = Depends(require_patient_access),
):
    return patient
