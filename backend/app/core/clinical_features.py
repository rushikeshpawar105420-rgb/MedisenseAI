"""
Clinical feature name mapping for SHAP explainability.

PROBLEM THIS SOLVES
--------------------
The XGBoost model is trained on engineered dataframe columns named like
"Lactate_last", "HR_max", "WBC_mean" — these are PhysioNet Sepsis Challenge
2019 style column names (base vital/lab name + an aggregation suffix:
_last / _mean / _max). SHAP explainability returns these same raw names,
which are meaningless to a doctor reading the UI.

This module is the single source of truth for turning a raw model feature
name into something a clinician can read at a glance:

    "Lactate_last"  ->  clinical_name="Serum Lactate", unit="mmol/L",
                         normal_range="<2.0"

It does NOT touch model loading, scaling, or SHAP value computation —
it is a pure presentation-layer mapping applied to already-computed
SHAP output.

USAGE
-----
    from app.core.clinical_features import enrich_feature, enrich_top_features

    # Single feature -> fully enriched dict
    enrich_feature("Lactate_last", value=3.1, shap_impact=0.42, direction="increases_risk")

    # A whole top_features list (handles both the new enriched shape and
    # legacy {feature, value, shap_impact, direction} records already in
    # the database, so old rows keep working after this change ships)
    enrich_top_features(prediction.top_features)
"""
from __future__ import annotations
from typing import Optional, TypedDict, List, Dict, Any


class ClinicalInfo(TypedDict):
    clinical_name: str
    unit: str
    normal_range: str
    normal_low: Optional[float]
    normal_high: Optional[float]


# ─────────────────────────────────────────────────────────────────────────
# Base clinical parameter dictionary.
#
# Keyed by the BASE physiological parameter name as it appears BEFORE the
# _last / _mean / _max aggregation suffix added by the feature engineering
# pipeline (see backend/app/simulation/simulator.py and
# artifacts/feature_columns.pkl — these are the exact 84 training columns,
# verified directly from the shipped model artifact).
#
# normal_low / normal_high are used to flag abnormal values in the UI.
# None on either side means "no bound in that direction".
# ─────────────────────────────────────────────────────────────────────────
CLINICAL_BASE_MAP: Dict[str, ClinicalInfo] = {
    "HR":         {"clinical_name": "Heart Rate",             "unit": "bpm",     "normal_range": "60–100",     "normal_low": 60,   "normal_high": 100},
    "O2Sat":      {"clinical_name": "SpO2",                   "unit": "%",       "normal_range": "≥94",        "normal_low": 94,   "normal_high": None},
    "Temp":       {"clinical_name": "Temperature",            "unit": "°C",      "normal_range": "36.5–37.5",  "normal_low": 36.5, "normal_high": 37.5},
    "SBP":        {"clinical_name": "Systolic BP",            "unit": "mmHg",    "normal_range": "≥100",       "normal_low": 100,  "normal_high": None},
    "DBP":        {"clinical_name": "Diastolic BP",            "unit": "mmHg",   "normal_range": "60–90",      "normal_low": 60,   "normal_high": 90},
    "MAP":        {"clinical_name": "Mean Arterial Pressure",  "unit": "mmHg",   "normal_range": "≥65",        "normal_low": 65,   "normal_high": None},
    "Resp":       {"clinical_name": "Respiratory Rate",        "unit": "/min",   "normal_range": "≤22",        "normal_low": None, "normal_high": 22},
    "WBC":        {"clinical_name": "WBC Count",               "unit": "k/μL",  "normal_range": "4–11",       "normal_low": 4,    "normal_high": 11},
    "Platelets":  {"clinical_name": "Platelets",                "unit": "k/μL", "normal_range": "150–400",    "normal_low": 150,  "normal_high": 400},
    "Creatinine": {"clinical_name": "Creatinine",                "unit": "mg/dL","normal_range": "<1.2",       "normal_low": None, "normal_high": 1.2},
    "Lactate":    {"clinical_name": "Serum Lactate",             "unit": "mmol/L","normal_range": "<2.0",      "normal_low": None, "normal_high": 2.0},
    "Glucose":    {"clinical_name": "Glucose",                   "unit": "mg/dL","normal_range": "70–140",     "normal_low": 70,   "normal_high": 140},
    "BaseExcess": {"clinical_name": "Base Excess",                "unit": "mEq/L","normal_range": "−2–2",      "normal_low": -2,   "normal_high": 2},
    "HCO3":       {"clinical_name": "Bicarbonate (HCO3)",         "unit": "mmol/L","normal_range": "22–26",    "normal_low": 22,   "normal_high": 26},
    "FiO2":       {"clinical_name": "FiO2",                       "unit": "fraction","normal_range": "0.21",   "normal_low": 0.21, "normal_high": 0.21},
    "pH":         {"clinical_name": "Arterial pH",                "unit": "",     "normal_range": "7.35–7.45", "normal_low": 7.35, "normal_high": 7.45},
    "PaCO2":      {"clinical_name": "PaCO2",                      "unit": "mmHg", "normal_range": "35–45",     "normal_low": 35,   "normal_high": 45},
    "BUN":        {"clinical_name": "Blood Urea Nitrogen",        "unit": "mg/dL","normal_range": "7–20",      "normal_low": 7,    "normal_high": 20},
    "Calcium":    {"clinical_name": "Calcium",                    "unit": "mg/dL","normal_range": "8.5–10.5",  "normal_low": 8.5,  "normal_high": 10.5},
    "Chloride":   {"clinical_name": "Chloride",                   "unit": "mmol/L","normal_range": "96–106",   "normal_low": 96,   "normal_high": 106},
    "Magnesium":  {"clinical_name": "Magnesium",                  "unit": "mg/dL","normal_range": "1.7–2.2",   "normal_low": 1.7,  "normal_high": 2.2},
    "Phosphate":  {"clinical_name": "Phosphate",                  "unit": "mg/dL","normal_range": "2.5–4.5",   "normal_low": 2.5,  "normal_high": 4.5},
    "Potassium":  {"clinical_name": "Potassium",                  "unit": "mmol/L","normal_range": "3.5–5.0",  "normal_low": 3.5,  "normal_high": 5.0},
    "Hct":        {"clinical_name": "Hematocrit",                 "unit": "%",    "normal_range": "36–46",     "normal_low": 36,   "normal_high": 46},
    "Hgb":        {"clinical_name": "Hemoglobin",                 "unit": "g/dL", "normal_range": "12–16",     "normal_low": 12,   "normal_high": 16},
    "Age":        {"clinical_name": "Age",                        "unit": "years","normal_range": "—",         "normal_low": None, "normal_high": None},
    "Gender":     {"clinical_name": "Gender",                     "unit": "",     "normal_range": "—",         "normal_low": None, "normal_high": None},
    "ICULOS":     {"clinical_name": "ICU Length of Stay",         "unit": "hours","normal_range": "—",         "normal_low": None, "normal_high": None},
    "HospAdmTime":{"clinical_name": "Hours Before ICU Admission", "unit": "hours","normal_range": "—",         "normal_low": None, "normal_high": None},
    "Unit1":      {"clinical_name": "MICU Indicator",             "unit": "",     "normal_range": "—",         "normal_low": None, "normal_high": None},
    "Unit2":      {"clinical_name": "SICU Indicator",             "unit": "",     "normal_range": "—",         "normal_low": None, "normal_high": None},
}

# Engineered / administrative columns that do NOT carry a _last/_mean/_max
# suffix (verified against artifacts/feature_columns.pkl).
CLINICAL_EXTRA_MAP: Dict[str, ClinicalInfo] = {
    "stay_length_hours": {"clinical_name": "Stay Length",                  "unit": "hours", "normal_range": "—", "normal_low": None, "normal_high": None},
    "n_measurements":    {"clinical_name": "Number of Measurements Taken", "unit": "",      "normal_range": "—", "normal_low": None, "normal_high": None},
    "index":              {"clinical_name": "Record Index",                "unit": "",      "normal_range": "—", "normal_low": None, "normal_high": None},
}

# Aggregation suffix -> human label appended to the clinical name, e.g.
# "Serum Lactate (Peak)" for Lactate_max.
SUFFIX_LABELS = {
    "last": "Latest",
    "mean": "Average",
    "max":  "Peak",
    "min":  "Lowest",
}


def _split_feature(raw_feature_name: str):
    """Split a raw model feature name into (base_name, suffix_label_or_None)."""
    for suffix, label in SUFFIX_LABELS.items():
        marker = f"_{suffix}"
        if raw_feature_name.endswith(marker):
            return raw_feature_name[: -len(marker)], label
    return raw_feature_name, None


def get_clinical_info(raw_feature_name: str) -> Dict[str, Any]:
    """
    Resolve a raw model feature name into clinical display metadata.

    Returns: raw_feature_name, clinical_name, unit, normal_range,
    normal_low, normal_high.

    Falls back to a humanized version of the raw name if no mapping is
    found, so an unmapped/future feature never breaks the API or UI —
    it just won't have a normal range to flag against.
    """
    if raw_feature_name in CLINICAL_EXTRA_MAP:
        info = CLINICAL_EXTRA_MAP[raw_feature_name]
        clinical_name = info["clinical_name"]
    else:
        base, suffix_label = _split_feature(raw_feature_name)
        info = CLINICAL_BASE_MAP.get(base)
        if info is None:
            humanized = base.replace("_", " ").strip() or raw_feature_name
            info = {"clinical_name": humanized, "unit": "", "normal_range": "—",
                     "normal_low": None, "normal_high": None}
        clinical_name = info["clinical_name"]
        if suffix_label:
            clinical_name = f"{clinical_name} ({suffix_label})"

    return {
        "raw_feature_name": raw_feature_name,
        "clinical_name":    clinical_name,
        "unit":              info["unit"],
        "normal_range":      info["normal_range"],
        "normal_low":        info["normal_low"],
        "normal_high":       info["normal_high"],
    }


def is_abnormal(value, normal_low, normal_high) -> bool:
    """True if value falls outside [normal_low, normal_high] (either bound optional)."""
    if value is None:
        return False
    try:
        value = float(value)
    except (TypeError, ValueError):
        return False
    if normal_low is not None and value < normal_low:
        return True
    if normal_high is not None and value > normal_high:
        return True
    return False


def enrich_feature(raw_feature_name: str, value, shap_impact, direction) -> Dict[str, Any]:
    """
    Build the full enriched feature object returned by the API:
    raw_feature_name, clinical_name, unit, normal_range, value,
    shap_impact, direction, is_abnormal.
    """
    info = get_clinical_info(raw_feature_name)
    return {
        "raw_feature_name": info["raw_feature_name"],
        "clinical_name":    info["clinical_name"],
        "unit":             info["unit"],
        "normal_range":     info["normal_range"],
        "value":            value,
        "shap_impact":      shap_impact,
        "direction":        direction,
        "is_abnormal":      is_abnormal(value, info["normal_low"], info["normal_high"]),
    }


def enrich_top_features(top_features: Optional[List[dict]]) -> List[Dict[str, Any]]:
    """
    Defensive enrichment for any top_features list pulled from the DB.

    Handles both the new enriched shape (already has clinical_name —
    passed through, re-deriving is_abnormal in case it's missing) and the
    legacy shape {feature, value, shap_impact, direction} produced before
    this clinical-naming change, so old prediction rows keep rendering
    correctly in the UI without a backfill migration.
    """
    if not top_features:
        return []
    enriched = []
    for item in top_features:
        raw_name = item.get("raw_feature_name") or item.get("feature")
        if not raw_name:
            continue
        enriched.append(
            enrich_feature(
                raw_name,
                item.get("value"),
                item.get("shap_impact"),
                item.get("direction"),
            )
        )
    return enriched