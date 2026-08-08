import sys, os
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd

from app.db.base import SessionLocal
from app.db.models.patient import Patient, PatientStatus
from app.simulation.data_loader import load_patient_frames


def seed_real_patients():
    """
    Creates one real Patient row per fixed Patient_ID (see data_loader.py),
    using the first CSV row for each patient. Skips patients that already
    exist (same idempotency pattern the old dummy seed() used).

    ward / bed_number / diagnosis are placeholder metadata — the dataset has
    no such fields and these are NOT model inputs, only display fields.
    """
    db = SessionLocal()
    try:
        frames = load_patient_frames()
        created = 0
        skipped = 0
        for pid, df in frames.items():
            patient_code = f"P-{pid}"
            if db.query(Patient).filter(Patient.patient_code == patient_code).first():
                skipped += 1
                continue

            first = df.iloc[0]
            age = int(first["Age"]) if "Age" in df.columns and pd.notna(first["Age"]) else 0
            gender = "Male" if ("Gender" in df.columns and first["Gender"] == 1) else "Female"

            patient = Patient(
                patient_code=patient_code,
                # Dataset has no real names — clearly-synthetic placeholder, not a model feature
                name=f"Patient {pid}",
                age=age,
                gender=gender,
                # Placeholders: dataset has no ward/bed/diagnosis fields, and none of these feed the model
                ward="ICU-Replay",
                bed_number=f"B-{pid}",
                diagnosis="Real ICU vitals (PhysioNet Sepsis Challenge dataset, replayed hour-by-hour)",
                status=PatientStatus.ACTIVE,
                admitted_at=datetime.now(timezone.utc),
            )
            db.add(patient)
            created += 1
        db.commit()
        print(f"Seeded {created} real patients (skipped {skipped} already existing)")
    finally:
        db.close()


if __name__ == "__main__":
    seed_real_patients()
