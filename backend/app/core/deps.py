"""
Auth dependencies
==================
FastAPI dependency callables used to protect routers:
  - get_current_user     : decode JWT -> load User, 401 if invalid/expired/inactive
  - require_role(*roles) : 403 if the current user's role isn't in `roles`
  - require_patient_access : for a route with a {patient_id} path param, 404 if the
                              patient doesn't exist, 403 unless the current user is
                              ADMIN, is the assigned DOCTOR (doctor_patient_assignments),
                              or is a NURSE assigned to the patient's ward
                              (nurse_ward_assignments).
  - require_admin        : 403 unless current_user.role == ADMIN (reserved for
                            Phase 3 admin-management routes).
  - get_visible_patients : same assignment-table logic as require_patient_access,
                            but filters an already-fetched list (for list endpoints).

These are intentionally kept separate from app/core/security.py (which only
knows about hashing/JWTs, not the DB) so security.py stays framework/DB free.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, JWTError
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.db.models.patient import Patient
from app.db.models.doctor_patient_assignment import DoctorPatientAssignment
from app.db.models.nurse_ward_assignment import NurseWardAssignment
from app.repositories.user_repo import UserRepo
from app.repositories.patient_repo import PatientRepo
from app.repositories.prediction_repo import _parse_uuid
from typing import List

# tokenUrl is only used by the OpenAPI docs "Authorize" button; the frontend
# calls /api/auth/login directly with JSON, not this form-encoded flow.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    user = UserRepo(db).get_by_id(user_id)
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is disabled")

    return user


def require_role(*roles: UserRole):
    """Dependency factory: 403 unless current_user.role is one of `roles`."""

    def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(r.value for r in roles)}",
            )
        return current_user

    return _check


def require_patient_access(
    patient_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Patient:
    """
    Dependency for any route with a `{patient_id}` path parameter.

    Raises 404 if the patient doesn't exist, 403 if `current_user` is not
    authorized to view them. Returns the loaded Patient row (callers may
    reuse it, or simply ignore the return value and rely on the side effect).

    Authorization model (Phase 1 assignment tables, replacing the old raw
    `User.ward == Patient.ward` string comparison):
      - ADMIN  : always allowed — sees every patient.
      - DOCTOR : allowed only if an ACTIVE row exists in
                 doctor_patient_assignments linking this doctor to this patient.
      - NURSE  : allowed only if an ACTIVE row exists in
                 nurse_ward_assignments linking this nurse to the patient's ward.
    """
    patient = db.query(Patient).filter(Patient.id == _parse_uuid(patient_id)).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    if current_user.role == UserRole.ADMIN:
        return patient

    if current_user.role == UserRole.DOCTOR:
        assigned = (
            db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == current_user.id,
                DoctorPatientAssignment.patient_id == patient.id,
                DoctorPatientAssignment.is_active.is_(True),
            )
            .first()
        )
        if not assigned:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this patient")
        return patient

    if current_user.role == UserRole.NURSE:
        ward_match = (
            db.query(NurseWardAssignment)
            .filter(
                NurseWardAssignment.nurse_id == current_user.id,
                NurseWardAssignment.ward == patient.ward,
                NurseWardAssignment.is_active.is_(True),
            )
            .first()
        )
        if not ward_match:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this patient's ward")
        return patient

    # Unknown/unsupported role — deny by default.
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this patient")


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency: 403 unless current_user.role == ADMIN.
    Defined now for Phase 3 admin-management routes — not wired into any
    route yet in this phase.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


def get_visible_patients(patients: List[Patient], current_user: User, db: Session) -> List[Patient]:
    """
    Filter an already-fetched list of patients down to what `current_user`
    may see, using the same Phase 1 assignment tables as
    `require_patient_access`. Used by list-style endpoints (which have no
    single `{patient_id}` path param to hang a Depends() off of).
    ADMIN sees the list unfiltered.
    """
    if current_user.role == UserRole.ADMIN:
        return patients

    if current_user.role == UserRole.DOCTOR:
        assigned_ids = {
            row.patient_id
            for row in db.query(DoctorPatientAssignment.patient_id).filter(
                DoctorPatientAssignment.doctor_id == current_user.id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        }
        return [p for p in patients if p.id in assigned_ids]

    if current_user.role == UserRole.NURSE:
        assigned_wards = {
            row.ward
            for row in db.query(NurseWardAssignment.ward).filter(
                NurseWardAssignment.nurse_id == current_user.id,
                NurseWardAssignment.is_active.is_(True),
            )
        }
        return [p for p in patients if p.ward in assigned_wards]

    return []