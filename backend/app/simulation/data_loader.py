"""
Real-data loader for the 10-patient replay engine.

Loads backend/../data/sepsis.csv (override with the SEPSIS_CSV_PATH env var),
filters it down to exactly the 10 fixed Patient_IDs below, and caches one
sorted-by-ICULOS DataFrame per patient in memory. The rest of the 546k-row
dataset is never held onto at runtime.
"""
import os
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_CSV_PATH = os.path.join(BASE, "data", "sepsis.csv")
CSV_PATH = os.environ.get("SEPSIS_CSV_PATH", DEFAULT_CSV_PATH)

# ── fixed patient cohort ───────────────────────────────────────────────────────
# 5 patients whose stay develops sepsis (SepsisLabel reaches 1) + 5 who stay
# stable throughout (SepsisLabel == 0 the whole stay). Do not change without
# also re-seeding the patients table.
SEPSIS_PATIENT_IDS = [639, 3064, 6504, 7416, 19743]
STABLE_PATIENT_IDS = [3353, 3946, 5349, 8432, 16063]
PATIENT_IDS = SEPSIS_PATIENT_IDS + STABLE_PATIENT_IDS

# Vitals/labs that have BOTH a dataset column and a _last/_max/_mean model
# feature (verified directly against artifacts/feature_columns.pkl).
VITAL_LAB_COLUMNS = [
    "HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp",
    "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "BUN", "Calcium",
    "Chloride", "Creatinine", "Glucose", "Lactate", "Magnesium",
    "Phosphate", "Potassium", "Hct", "Hgb", "WBC", "Platelets",
]

# Columns that only ever appear as *_last in feature_columns.pkl (no
# _max/_mean variant exists for these).
LAST_ONLY_COLUMNS = ["Age", "Gender", "HospAdmTime", "Unit1", "Unit2"]

_patient_frames = None  # cache: {Patient_ID (int): DataFrame sorted by ICULOS}


def load_patient_frames() -> dict:
    """
    Returns {Patient_ID: DataFrame} for the 10 fixed patients, sorted by
    ICULOS ascending (oldest hour first). Cached after first call so the CSV
    is only read once per process.
    """
    global _patient_frames
    if _patient_frames is not None:
        return _patient_frames

    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(
            f"sepsis.csv not found at '{CSV_PATH}'. Place the dataset there, "
            f"or set the SEPSIS_CSV_PATH environment variable to its location."
        )

    df = pd.read_csv(CSV_PATH, dtype={"Patient_ID": str})
    # Patient_ID is a zero-padded string in the raw CSV (e.g. "000639"), so
    # compare on the numeric value rather than exact string match.
    numeric_pid = pd.to_numeric(df["Patient_ID"], errors="coerce")
    df = df[numeric_pid.isin(PATIENT_IDS)].copy()
    df["Patient_ID"] = numeric_pid[numeric_pid.isin(PATIENT_IDS)].astype(int)

    frames = {}
    for pid in PATIENT_IDS:
        sub = df[df["Patient_ID"] == pid].sort_values("ICULOS").reset_index(drop=True)
        if sub.empty:
            print(f"  WARNING: Patient_ID {pid} not found in {CSV_PATH} — skipping")
            continue
        frames[pid] = sub

    _patient_frames = frames
    print(f"Loaded {len(frames)}/{len(PATIENT_IDS)} real patients from {CSV_PATH}")
    return frames
