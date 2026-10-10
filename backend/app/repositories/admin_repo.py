"""
AdminRepo
=========
Phase 3. Data-access helpers for the Admin router — admit/release patients,
create doctor/nurse accounts (extending scripts/create_admin.py), and manage
the Phase 1 assignment tables (doctor_patient_assignments,
nurse_ward_assignments). Kept separate from PatientRepo/UserRepo (which stay
untouched) since these are admin-only write operations with their own
validation rules.
"""

import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import utcnow
from app.db.models.doctor_patient_assignment import DoctorPatientAssignment
from app.db.models.nurse_ward_assignment import NurseWardAssignment
from app.db.models.patient import Patient, PatientStatus
from app.db.models.user import User, UserRole


class AdminRepo:
    def __init__(self, db: Session):
        self.db = db

    # ── Patients: admit / release / list ────────────────────────────────

    def _generate_patient_code(self) -> str:
        for _ in range(10):
            candidate = f"PT-{uuid.uuid4().hex[:8].upper()}"
            if not self.db.query(Patient).filter(Patient.patient_code == candidate).first():
                return candidate
        raise RuntimeError("Could not generate a unique patient_code")

    def admit_patient(self, data: dict, admitted_by: uuid.UUID) -> Patient:
        """Create a real (non-CSV-seeded) Patient row with status ACTIVE."""
        code = (data.pop("patient_code", None) or "").strip() or None
        if code:
            if self.db.query(Patient).filter(Patient.patient_code == code).first():
                raise ValueError(f"patient_code '{code}' already exists")
        else:
            code = self._generate_patient_code()

        patient = Patient(
            patient_code=code,
            status=PatientStatus.ACTIVE,
            admitted_at=utcnow(),
            admitted_by=admitted_by,
            **data,
        )
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return patient

    def release_patient(self, patient: Patient, status: PatientStatus, released_by: uuid.UUID) -> Patient:
        """Sets status to a non-ACTIVE value; never deletes linked data."""
        patient.status = status
        patient.released_by = released_by
        patient.released_at = utcnow()
        self.db.commit()
        self.db.refresh(patient)
        return patient

    def list_all_patients(self, status_filter: Optional[PatientStatus] = None) -> List[Patient]:
        q = self.db.query(Patient)
        if status_filter is not None:
            q = q.filter(Patient.status == status_filter)
        return q.order_by(Patient.admitted_at.desc()).all()

    def ward_allocation(self) -> List[Patient]:
        """Active patients only, ordered for grouping by ward in the router."""
        return (
            self.db.query(Patient)
            .filter(Patient.status == PatientStatus.ACTIVE)
            .order_by(Patient.ward.asc(), Patient.bed_number.asc())
            .all()
        )

    # ── Staff accounts (extends scripts/create_admin.py) ────────────────

    def list_staff(self, role: UserRole) -> List[User]:
        return self.db.query(User).filter(User.role == role).order_by(User.full_name.asc()).all()

    def create_staff(self, email: str, full_name: str, password: str, role: UserRole,
                      ward: Optional[str] = None) -> User:
        if self.db.query(User).filter(User.email == email.lower()).first():
            raise ValueError(f"a user with email '{email}' already exists")
        user = User(
            email=email.lower(),
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
            ward=ward,
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ── Doctor ↔ Patient assignments ────────────────────────────────────

    def assign_doctor_patient(self, doctor_id: uuid.UUID, patient_id: uuid.UUID) -> DoctorPatientAssignment:
        existing = (
            self.db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == doctor_id,
                DoctorPatientAssignment.patient_id == patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
            .first()
        )
        if existing:
            return existing  # idempotent — already assigned
        row = DoctorPatientAssignment(
            doctor_id=doctor_id,
            patient_id=patient_id,
            assigned_at=utcnow(),
            is_active=True,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def unassign_doctor_patient(self, assignment_id: uuid.UUID) -> Optional[DoctorPatientAssignment]:
        row = self.db.query(DoctorPatientAssignment).filter(DoctorPatientAssignment.id == assignment_id).first()
        if not row:
            return None
        row.is_active = False
        row.unassigned_at = utcnow()
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_doctor_assignments(self, active_only: bool = True) -> List[DoctorPatientAssignment]:
        q = self.db.query(DoctorPatientAssignment)
        if active_only:
            q = q.filter(DoctorPatientAssignment.is_active.is_(True))
        return q.order_by(DoctorPatientAssignment.assigned_at.desc()).all()

    # ── Nurse ↔ Ward assignments ─────────────────────────────────────────

    def assign_nurse_ward(self, nurse_id: uuid.UUID, ward: str) -> NurseWardAssignment:
        existing = (
            self.db.query(NurseWardAssignment)
            .filter(
                NurseWardAssignment.nurse_id == nurse_id,
                NurseWardAssignment.ward == ward,
                NurseWardAssignment.is_active.is_(True),
            )
            .first()
        )
        if existing:
            return existing  # idempotent — already assigned
        row = NurseWardAssignment(
            nurse_id=nurse_id,
            ward=ward,
            assigned_at=utcnow(),
            is_active=True,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def unassign_nurse_ward(self, assignment_id: uuid.UUID) -> Optional[NurseWardAssignment]:
        row = self.db.query(NurseWardAssignment).filter(NurseWardAssignment.id == assignment_id).first()
        if not row:
            return None
        row.is_active = False
        row.unassigned_at = utcnow()
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_nurse_assignments(self, active_only: bool = True) -> List[NurseWardAssignment]:
        q = self.db.query(NurseWardAssignment)
        if active_only:
            q = q.filter(NurseWardAssignment.is_active.is_(True))
        return q.order_by(NurseWardAssignment.assigned_at.desc()).all()