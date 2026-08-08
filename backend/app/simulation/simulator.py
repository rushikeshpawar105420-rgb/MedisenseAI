import sys, os
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import asyncio
import pandas as pd
import numpy as np
import joblib

from app.db.base import SessionLocal
from app.db.models.patient import Patient, PatientStatus
from app.db.models.observation import Observation
from app.db.models.prediction import Prediction
from app.db.models.alert import Alert, AlertStatus
from app.core.clinical_features import enrich_feature
from app.core.config import settings
from app.simulation.data_loader import (
    load_patient_frames,
    PATIENT_IDS,
    VITAL_LAB_COLUMNS,
    LAST_ONLY_COLUMNS,
)

# ── load artifacts (unchanged) ─────────────────────────────────────────────────
BASE      = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ARTIFACTS = os.path.join(BASE, "artifacts")

model    = joblib.load(os.path.join(ARTIFACTS, "xgb_model.pkl"))
imputer  = joblib.load(os.path.join(ARTIFACTS, "imputer.pkl"))
scaler   = joblib.load(os.path.join(ARTIFACTS, "scaler.pkl"))
features = joblib.load(os.path.join(ARTIFACTS, "feature_columns.pkl"))

print(f"Loaded model with {len(features)} features")
print(f"First 5 feature names: {features[:5]}")

# ── per-patient replay progress ────────────────────────────────────────────────
# How many of each patient's real hours have been revealed so far.
# In-memory only: restarting the backend resets every patient back to hour 0.
_progress: dict = {}


def _clean(v):
    """None-safe float conversion for a pandas scalar that may be NaN."""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return float(v)


# ── expanding-window feature builder ───────────────────────────────────────────
def build_feature_row(pid: int, hour_index: int, frames: dict):
    """
    Builds the model's 84 feature columns using an EXPANDING WINDOW: last/max
    /mean computed across ALL of this patient's real hours revealed so far
    (rows 0..hour_index inclusive) — not just the current row, not the full stay.

    Returns (row_dict, current_row) where current_row is the just-revealed hour
    (used for the Observation write and for stay_length_hours).
    """
    df = frames[pid]
    window = df.iloc[: hour_index + 1]
    current = window.iloc[-1]

    row = {col: np.nan for col in features}

    for base in VITAL_LAB_COLUMNS:
        if base not in df.columns:
            continue
        last_col, max_col, mean_col = f"{base}_last", f"{base}_max", f"{base}_mean"
        series = window[base].dropna()

        cur_val = current.get(base)
        if last_col in row:
            if pd.notna(cur_val):
                row[last_col] = float(cur_val)
            elif not series.empty:
                # this hour's own reading is missing — fall back to the most
                # recent known value, same "last known" semantics as the
                # PhysioNet feature engineering this model was trained on
                row[last_col] = float(series.iloc[-1])

        if not series.empty:
            if max_col in row:
                row[max_col] = float(series.max())
            if mean_col in row:
                row[mean_col] = float(series.mean())

    for base in LAST_ONLY_COLUMNS:
        col = f"{base}_last"
        if col in row and base in df.columns and pd.notna(current.get(base)):
            row[col] = float(current[base])

    if "stay_length_hours" in row:
        row["stay_length_hours"] = float(current["ICULOS"])

    if "n_measurements" in row:
        # INTERPRETATION (not defined anywhere in the original codebase):
        # total count of non-null vital/lab readings across every hour
        # revealed so far for this patient (cumulative, across all 25
        # vital/lab columns and all revealed rows).
        row["n_measurements"] = float(window[VITAL_LAB_COLUMNS].notna().sum().sum())

    # "index" is the one column in feature_columns.pkl with no dataset
    # equivalent — left as NaN for the imputer to handle exactly as it
    # already does for any other missing column.

    return row, current


# ── risk classifier (unchanged) ────────────────────────────────────────────────
def classify_risk(prob: float) -> str:
    if prob >= 0.8: return "CRITICAL"
    if prob >= 0.6: return "HIGH"
    if prob >= 0.4: return "MEDIUM"
    return "LOW"


# ── top SHAP features (unchanged) ──────────────────────────────────────────────
def get_top_features(shap_vals, feature_vals, n=5):
    """
    Pick the n features with the largest |SHAP impact| and return them as
    clinically-readable objects (clinical_name, unit, normal_range, etc.)
    instead of raw dataframe column names. The underlying SHAP ranking and
    magnitude logic is unchanged — only the returned object shape is enriched
    for display. See app/core/clinical_features.py for the mapping itself.

    NOTE: `feature_vals` must be the unscaled (post-imputation) feature
    values, e.g. X_imputed.values[0] — NOT the StandardScaler-transformed
    values the model actually runs on. The scaled values are z-scores with
    no clinical meaning (a HR of -1.2 means nothing to a doctor), so they
    must never be shown next to a unit/normal range. SHAP itself is still
    computed on the scaled feature space the model was trained on; this
    only changes which value accompanies each feature for display.
    """
    pairs = sorted(
        zip(features, shap_vals, feature_vals),
        key=lambda x: abs(x[1]),
        reverse=True
    )[:n]
    return [
        enrich_feature(
            raw_feature_name=name,
            value=round(float(val), 3),
            shap_impact=round(float(shap), 4),
            direction="increases_risk" if shap > 0 else "decreases_risk",
        )
        for name, shap, val in pairs
    ]


# ── alert engine (unchanged) ───────────────────────────────────────────────────
def maybe_create_alert(db, patient_id, prediction):
    prob = prediction.sepsis_probability
    if prob < 0.6:
        return
    exists = db.query(Alert).filter(
        Alert.patient_id == patient_id,
        Alert.alert_type == "SEPSIS_RISK",
        Alert.status     == AlertStatus.OPEN
    ).first()
    if exists:
        return
    severity = "CRITICAL" if prob >= 0.8 else "HIGH"
    alert = Alert(
        patient_id    = patient_id,
        prediction_id = prediction.id,
        alert_type    = "SEPSIS_RISK",
        severity      = severity,
        message       = f"Sepsis probability {prob:.0%} — immediate clinical review required",
        status        = AlertStatus.OPEN,
    )
    db.add(alert)
    db.commit()
    print(f"  ALERT created: {severity} for patient {patient_id}")


# ── single patient replay tick ─────────────────────────────────────────────────
def run_replay_tick(db, patient, pid: int, frames: dict):
    try:
        df = frames[pid]
        hour_index = _progress.get(pid, 0)

        if hour_index >= len(df):
            # real hours exhausted — freeze at the last real reading rather
            # than looping back to hour 0 or generating synthetic continuation
            return

        row, current = build_feature_row(pid, hour_index, frames)
        _progress[pid] = hour_index + 1

        X = pd.DataFrame([row], columns=features)

        X_imputed = pd.DataFrame(imputer.transform(X),       columns=features)
        X_scaled  = pd.DataFrame(scaler.transform(X_imputed), columns=features)

        prob = float(model.predict_proba(X_scaled)[0][1])
        risk = classify_risk(prob)

        # SHAP
        try:
            import shap
            explainer = shap.TreeExplainer(model)
            sv        = explainer.shap_values(X_scaled)
            if isinstance(sv, list):
                sv = sv[1]
            sv_list   = sv[0].tolist()
            # Display value must be the unscaled, post-imputation value
            # (X_imputed) so it lines up with the unit/normal_range shown
            # in the UI. X_scaled is a z-score and has no clinical meaning.
            top       = get_top_features(sv_list, X_imputed.values[0].tolist())
            shap_dict = dict(zip(features, sv_list))
        except Exception:
            sv_list, top, shap_dict = [], [], {}

        vitals = {
            "heart_rate":       _clean(current.get("HR")),
            "systolic_bp":      _clean(current.get("SBP")),
            "diastolic_bp":     _clean(current.get("DBP")),
            "temperature":      _clean(current.get("Temp")),
            "spo2":             _clean(current.get("O2Sat")),
            "respiratory_rate": _clean(current.get("Resp")),
            "map_value":        _clean(current.get("MAP")),
            "wbc":              _clean(current.get("WBC")),
            "creatinine":       _clean(current.get("Creatinine")),
            "lactate":          _clean(current.get("Lactate")),
            "glucose":          _clean(current.get("Glucose")),
            # not in the real dataset's relevant columns — no bilirubin source
            "bilirubin":        None,
            "platelets":        _clean(current.get("Platelets")),
        }

        # save observation (real vitals from this hour)
        obs = Observation(
            patient_id       = patient.id,
            raw_vitals       = vitals,
            recorded_at = datetime.now(timezone.utc),
            **vitals,
        )
        db.add(obs)
        db.flush()

        # save prediction
        pred = Prediction(
            patient_id         = patient.id,
            observation_id     = obs.id,
            sepsis_probability = round(prob, 4),
            risk_level         = risk,
            shap_values        = shap_dict,
            top_features       = top,
            feature_vector     = {col: round(float(v), 4) for col, v in zip(features, X_scaled.values[0])},
            model_version      = "v1.0",
            predicted_at = datetime.now(timezone.utc),
        )
        db.add(pred)
        db.commit()
        db.refresh(pred)

        real_label = current.get("SepsisLabel")
        print(f"  [{patient.patient_code}] hour={int(current['ICULOS'])} "
              f"prob={prob:.3f} risk={risk} (real SepsisLabel={real_label})")
        maybe_create_alert(db, patient.id, pred)

    except Exception as e:
        db.rollback()
        print(f"  ERROR replaying {getattr(patient, 'patient_code', pid)}: {e}")


# ── main loop ───────────────────────────────────────────────────────────────────
async def replay_loop():
    interval = settings.PREDICTION_INTERVAL_SECONDS
    print(f"Replay engine started — running every {interval} seconds")
    frames = load_patient_frames()
    while True:
        db = SessionLocal()
        try:
            patients = db.query(Patient).filter(
                Patient.status == PatientStatus.ACTIVE
            ).all()
            by_code = {p.patient_code: p for p in patients}
            print(f"\n[{datetime.now(timezone.utc).strftime('%H:%M:%S')} UTC] Running real-data replay...")
            for pid in PATIENT_IDS:
                patient = by_code.get(f"P-{pid}")
                if patient is None or pid not in frames:
                    continue
                run_replay_tick(db, patient, pid, frames)
        finally:
            db.close()
        await asyncio.sleep(interval)
