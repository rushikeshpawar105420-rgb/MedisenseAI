from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.core.deps import get_current_user, require_ward_access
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
    if current_user.role == UserRole.NURSE:
        # Nurses only see patients in their own ward.
        patients = [p for p in patients if p.ward == current_user.ward]
    return patients


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = PatientRepo(db).get_by_id(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    require_ward_access(patient.ward, current_user)
    return patient
