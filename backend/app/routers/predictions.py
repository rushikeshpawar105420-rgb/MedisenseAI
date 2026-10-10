import uuid
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.db.models.user import User
from app.core.deps import get_current_user, require_patient_access
from app.db.models.patient import Patient
from app.repositories.prediction_repo import PredictionRepo
from app.schemas.prediction import PredictionResponse, TimelinePoint
from app.db.models.prediction import Prediction as PredictionModel
from app.core.clinical_features import enrich_top_features
from typing import List
from datetime import datetime, timezone, timedelta
from sqlalchemy import func
import uuid

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter()

@router.get("/latest/{patient_id}", response_model=PredictionResponse)
def get_latest(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Patient = Depends(require_patient_access),
):
    pred = PredictionRepo(db).get_latest_by_patient(patient_id)
    if not pred:
        raise HTTPException(status_code=404, detail="No predictions found")
    return pred

@router.get("/timeline/{patient_id}", response_model=List[TimelinePoint])
def get_timeline(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Patient = Depends(require_patient_access),
):
    history = PredictionRepo(db).get_history(patient_id, limit=50)
    return [
        TimelinePoint(
            time=p.predicted_at.isoformat(),
            probability=round(p.sepsis_probability, 3),
            risk_level=p.risk_level
        )
        for p in reversed(history)
    ]

@router.get("/explain/{prediction_id}")
def explain(prediction_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    pred = PredictionRepo(db).get_by_id(prediction_id)
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return {
        "prediction_id": str(pred.id),
        "sepsis_probability": pred.sepsis_probability,
        "risk_level": pred.risk_level,
        "top_features": enrich_top_features(pred.top_features),
    }

@router.get("/24hr-report/{patient_id}")
def get_24hr_report(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Patient = Depends(require_patient_access),
):
    """
    Rolling clinical summary based on latest available prediction timestamp.
    Windows: Last 1h, 3h, 6h, 24h — calculated from latest prediction, NOT wall clock.
    Now includes: peak_time, readings array, and latest vitals per window.
    """
    from app.db.models.observation import Observation
    from app.repositories.prediction_repo import _parse_uuid

    pid   = _parse_uuid(patient_id)
    since = datetime.now(timezone.utc) - timedelta(hours=25)

    predictions = (
        db.query(PredictionModel)
        .filter(
            PredictionModel.patient_id == pid,
            PredictionModel.predicted_at >= since
        )
        .order_by(PredictionModel.predicted_at.asc())
        .all()
    )

    if not predictions:
        return {"windows": [], "interpretation": [], "latest_timestamp": None}

    # Fetch all observations in same window for vitals lookup
    observations = (
        db.query(Observation)
        .filter(
            Observation.patient_id == pid,
            Observation.recorded_at >= since
        )
        .order_by(Observation.recorded_at.asc())
        .all()
    )

    def classify(prob):
        if prob >= 0.8: return "CRITICAL"
        if prob >= 0.6: return "HIGH"
        if prob >= 0.4: return "MEDIUM"
        return "LOW"

    def fmt_time(dt):
        return dt.astimezone(IST).strftime("%I:%M %p").lstrip("0")

    def fmt_datetime(dt):
        return dt.astimezone(IST).strftime("%d %b %I:%M %p")

    def fmt_iso(dt):
        return dt.astimezone(IST).isoformat()

    def calc_trend(preds):
        if len(preds) < 2:
            return "Stable"
        mid = len(preds) // 2
        first_half_avg  = sum(p.sepsis_probability for p in preds[:mid]) / mid
        second_half_avg = sum(p.sepsis_probability for p in preds[mid:]) / (len(preds) - mid)
        delta = second_half_avg - first_half_avg
        if delta > 0.05:   return "Rising"
        elif delta < -0.05: return "Falling"
        return "Stable"

    def nearest_obs(pred, obs_list):
        """Find observation recorded within 2 minutes of prediction."""
        best = None
        best_delta = float("inf")
        for o in obs_list:
            delta = abs((o.recorded_at - pred.predicted_at).total_seconds())
            if delta < best_delta:
                best_delta = delta
                best = o
        return best if best_delta <= 120 else None

    def obs_vitals(obs):
        if not obs:
            return None
        return {
            "heart_rate":       obs.heart_rate,
            "systolic_bp":      obs.systolic_bp,
            "diastolic_bp":     obs.diastolic_bp,
            "temperature":      obs.temperature,
            "spo2":             obs.spo2,
            "respiratory_rate": obs.respiratory_rate,
            "map_value":        obs.map_value,
            "lactate":          obs.lactate,
            "creatinine":       obs.creatinine,
            "wbc":              obs.wbc,
            "glucose":          obs.glucose,
            "platelets":        obs.platelets,
        }

    def abnormal_flags(vitals):
        """Return list of abnormal vital signs with clinical context."""
        if not vitals:
            return []
        flags = []
        hr  = vitals.get("heart_rate")
        sbp = vitals.get("systolic_bp")
        spo = vitals.get("spo2")
        tmp = vitals.get("temperature")
        rr  = vitals.get("respiratory_rate")
        lac = vitals.get("lactate")
        cr  = vitals.get("creatinine")
        wbc = vitals.get("wbc")
        mp  = vitals.get("map_value")

        if hr  and hr  > 100: flags.append(f"HR {hr:.0f} bpm ↑ (normal 60–100)")
        if hr  and hr  < 60:  flags.append(f"HR {hr:.0f} bpm ↓ (normal 60–100)")
        if sbp and sbp < 100: flags.append(f"SBP {sbp:.0f} mmHg ↓ (normal ≥100)")
        if spo and spo < 94:  flags.append(f"SpO₂ {spo:.0f}% ↓ (normal ≥94%)")
        if tmp and tmp > 38.3:flags.append(f"Temp {tmp:.1f}°C ↑ (normal 36.5–37.5)")
        if tmp and tmp < 36.0:flags.append(f"Temp {tmp:.1f}°C ↓ (normal 36.5–37.5)")
        if rr  and rr  > 22:  flags.append(f"RR {rr:.0f}/min ↑ (normal ≤22)")
        if lac and lac > 2.0: flags.append(f"Lactate {lac:.1f} mmol/L ↑ (normal <2.0)")
        if cr  and cr  > 1.2: flags.append(f"Creatinine {cr:.2f} mg/dL ↑ (normal <1.2)")
        if wbc and wbc > 12:  flags.append(f"WBC {wbc:.1f} k/μL ↑ (normal 4–11)")
        if wbc and wbc < 4:   flags.append(f"WBC {wbc:.1f} k/μL ↓ (normal 4–11)")
        if mp  and mp  < 65:  flags.append(f"MAP {mp:.0f} mmHg ↓ (target ≥65)")
        return flags

    def clinical_action(avg_prob, trend):
        if avg_prob >= 0.80:
            return ("CRITICAL",
                    "Activate Sepsis Hour-1 Bundle NOW: "
                    "(1) Measure lactate — if ≥2 mmol/L, repeat within 2h. "
                    "(2) Draw blood cultures ×2 before antibiotics. "
                    "(3) Start broad-spectrum IV antibiotics. "
                    "(4) 30 mL/kg crystalloid bolus if MAP <65.")
        if avg_prob >= 0.60 and trend == "Rising":
            return ("HIGH",
                    "Risk HIGH and rising — escalate monitoring urgently: "
                    "Reassess vitals every 15 min. "
                    "Check lactate and MAP now. "
                    "Prepare sepsis bundle if no improvement in 30 min.")
        if avg_prob >= 0.60:
            return ("HIGH",
                    "Risk HIGH — increase monitoring frequency: "
                    "Check lactate and MAP. "
                    "Review fluid balance. "
                    "Notify senior clinician.")
        if avg_prob >= 0.40:
            return ("MODERATE",
                    "Risk MODERATE — close observation: "
                    "Monitor vitals every 30 min. "
                    "Watch for rising HR, falling BP, or SpO₂ <94%.")
        return ("LOW",
                "Risk LOW — routine monitoring. "
                "Continue current management. Reassess in 1 hour.")

    latest_pred = predictions[-1]
    anchor_ts   = latest_pred.predicted_at
    latest_obs  = observations[-1] if observations else None

    window_defs = [
        {"label": "Last 1 Hour",   "hours": 1},
        {"label": "Last 3 Hours",  "hours": 3},
        {"label": "Last 6 Hours",  "hours": 6},
        {"label": "Last 24 Hours", "hours": 24},
    ]

    report_windows = []
    for wdef in window_defs:
        cutoff      = anchor_ts - timedelta(hours=wdef["hours"])
        window_preds = [p for p in predictions if p.predicted_at >= cutoff]
        window_obs   = [o for o in observations if o.recorded_at >= cutoff]

        if not window_preds:
            report_windows.append({
                "label":       wdef["label"],
                "count":       0,
                "avg_risk":    None,
                "min_risk":    None,
                "max_risk":    None,
                "alert_count": 0,
                "trend":       "Stable",
                "has_data":    False,
                # enriched fields
                "peak_time":   None,
                "peak_risk":   None,
                "readings":    [],
                "latest_vitals":  None,
                "abnormal_flags": [],
                "risk_zone":   None,
                "clinical_action": None,
                "top_features": None,
            })
            continue

        probs     = [p.sepsis_probability for p in window_preds]
        avg_prob  = sum(probs) / len(probs)
        trend     = calc_trend(window_preds)
        peak_pred = max(window_preds, key=lambda p: p.sepsis_probability)

        # Per-reading breakdown (time + probability + risk level)
        readings = [
            {
                "time":        fmt_time(p.predicted_at),
                "time_iso":    fmt_iso(p.predicted_at),
                "probability": round(p.sepsis_probability * 100, 1),
                "risk_level":  p.risk_level,
            }
            for p in window_preds
        ]

        # Latest vitals inside this window
        window_latest_obs = window_obs[-1] if window_obs else None
        vitals = obs_vitals(window_latest_obs)

        zone, action = clinical_action(avg_prob, trend)

        # Top SHAP features from the peak prediction in this window
        top_features = enrich_top_features(peak_pred.top_features) if peak_pred.top_features else None

        report_windows.append({
            "label":       wdef["label"],
            "count":       len(window_preds),
            "avg_risk":    round(avg_prob * 100, 1),
            "min_risk":    round(min(probs) * 100, 1),
            "max_risk":    round(max(probs) * 100, 1),
            "alert_count": len([p for p in window_preds if p.sepsis_probability >= 0.6]),
            "trend":       trend,
            "has_data":    True,
            # enriched fields
            "peak_time":      fmt_time(peak_pred.predicted_at),
            "peak_risk":      round(peak_pred.sepsis_probability * 100, 1),
            "readings":       readings,
            "latest_vitals":  vitals,
            "abnormal_flags": abnormal_flags(vitals),
            "risk_zone":      zone,
            "clinical_action": action,
            "top_features":   top_features,
        })

    # ── Clinical Interpretation ──
    interpretation = []
    last_1h  = report_windows[0]
    last_3h  = report_windows[1]
    last_6h  = report_windows[2]
    last_24h = report_windows[3]

    if last_1h["has_data"]:
        interpretation.append(f"Current risk trend is {last_1h['trend'].lower()}.")

    if last_6h["has_data"] and last_24h["has_data"]:
        delta_6h = (last_6h["avg_risk"] or 0) - (last_24h["avg_risk"] or 0)
        if delta_6h > 10:
            interpretation.append(
                f"Risk has increased significantly in the last 6 hours "
                f"(avg {last_6h['avg_risk']:.1f}% vs 24h avg {last_24h['avg_risk']:.1f}%)."
            )
        elif delta_6h < -10:
            interpretation.append(
                f"Risk has decreased over the last 6 hours "
                f"(avg {last_6h['avg_risk']:.1f}% vs 24h avg {last_24h['avg_risk']:.1f}%)."
            )

    alert_counts = {
        "1 hour":  last_1h.get("alert_count", 0),
        "3 hours": last_3h.get("alert_count", 0),
        "6 hours": last_6h.get("alert_count", 0),
    }
    if any(v > 0 for v in alert_counts.values()):
        peak_window = max(alert_counts, key=alert_counts.get)
        interpretation.append(
            f"Most alerts in the last {peak_window} ({alert_counts[peak_window]} alerts)."
        )

    peak_pred_global = max(predictions, key=lambda p: p.sepsis_probability)
    interpretation.append(
        f"Risk peaked at {peak_pred_global.sepsis_probability * 100:.0f}% at "
        f"{fmt_time(peak_pred_global.predicted_at)}."
    )

    if last_24h["has_data"] and last_24h["count"] >= 4:
        if last_24h["trend"] == "Rising":
            interpretation.append("Patient has shown progressive deterioration over 24 hours.")
        elif last_24h["trend"] == "Falling":
            interpretation.append("Patient condition has been improving over 24 hours.")
        else:
            interpretation.append("Patient risk has remained broadly stable over 24 hours.")

    return {
        "windows":            report_windows,
        "interpretation":     interpretation,
        "latest_timestamp":   fmt_datetime(latest_pred.predicted_at),
        "current_risk_pct":   round(latest_pred.sepsis_probability * 100, 1),
        "current_risk_level": latest_pred.risk_level,
    }


@router.get("/journey/{patient_id}")
def get_patient_journey(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Patient = Depends(require_patient_access),
):
    
    from app.db.models.observation import Observation
    from app.db.models.alert import Alert
    from app.repositories.prediction_repo import _parse_uuid

    pid = _parse_uuid(patient_id)

    predictions = (
        db.query(PredictionModel)
        .filter(PredictionModel.patient_id == pid)
        .order_by(PredictionModel.predicted_at.asc())
        .all()
    )

    if not predictions:
        return {"events": [], "summary": None}

    alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == pid)
        .order_by(Alert.created_at.asc())
        .all()
    )

    observations = (
        db.query(Observation)
        .filter(Observation.patient_id == pid)
        .order_by(Observation.recorded_at.asc())
        .all()
    )

    events = []

    first_pred = predictions[0]
    events.append({
        "type":      "ADMISSION",
        "title":     "Patient Admitted to ICU",
        "time":      first_pred.predicted_at.isoformat(),
        "summary":   f"Initial sepsis risk assessed at {first_pred.sepsis_probability:.0%}",
        "risk_level": first_pred.risk_level,
        "details": {
            "probability": first_pred.sepsis_probability,
            "top_features": enrich_top_features(first_pred.top_features),
        }
    })

    prev_prob = predictions[0].sepsis_probability
    for pred in predictions[1:]:
        curr_prob = pred.sepsis_probability
        change    = curr_prob - prev_prob

        if change >= 0.15 and curr_prob >= 0.6:
            obs = next((o for o in observations
                       if abs((o.recorded_at - pred.predicted_at).total_seconds()) < 60), None)
            events.append({
                "type":      "DETERIORATION",
                "title":     "Risk Escalation Detected",
                "time":      pred.predicted_at.isoformat(),
                "summary":   f"Sepsis probability increased from {prev_prob:.0%} to {curr_prob:.0%}",
                "risk_level": pred.risk_level,
                "details": {
                    "prob_before":  round(prev_prob, 3),
                    "prob_after":   round(curr_prob, 3),
                    "top_features": enrich_top_features(pred.top_features),
                    "vitals": {
                        "heart_rate":       obs.heart_rate       if obs else None,
                        "systolic_bp":      obs.systolic_bp      if obs else None,
                        "diastolic_bp":     obs.diastolic_bp     if obs else None,
                        "temperature":      obs.temperature      if obs else None,
                        "spo2":             obs.spo2             if obs else None,
                        "respiratory_rate": obs.respiratory_rate if obs else None,
                        "map_value":        obs.map_value        if obs else None,
                        "wbc":              obs.wbc              if obs else None,
                        "creatinine":       obs.creatinine       if obs else None,
                        "lactate":          obs.lactate          if obs else None,
                        "glucose":          obs.glucose          if obs else None,
                        "platelets":        obs.platelets        if obs else None,
                    } if obs else {}
                }
            })

        if change <= -0.15 and prev_prob >= 0.6:
            events.append({
                "type":      "IMPROVEMENT",
                "title":     "Clinical Improvement",
                "time":      pred.predicted_at.isoformat(),
                "summary":   f"Sepsis probability decreased from {prev_prob:.0%} to {curr_prob:.0%}",
                "risk_level": pred.risk_level,
                "details": {
                    "prob_before":  round(prev_prob, 3),
                    "prob_after":   round(curr_prob, 3),
                    "top_features": enrich_top_features(pred.top_features),
                }
            })

        prev_prob = curr_prob

    for alert in alerts:
        events.append({
            "type":      "ALERT",
            "title":     f"{alert.severity} Alert Generated",
            "time":      alert.created_at.isoformat(),
            "summary":   alert.message,
            "risk_level": alert.severity,
            "details": {
                "status":          alert.status,
                "acknowledged_by": alert.acknowledged_by,
                "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
            }
        })

    last_pred = predictions[-1]
    last_obs  = observations[-1] if observations else None
    events.append({
        "type":      "CURRENT",
        "title":     "Current Status",
        "time":      last_pred.predicted_at.isoformat(),
        "summary":   f"Latest reading: {last_pred.sepsis_probability:.0%} — {last_pred.risk_level}",
        "risk_level": last_pred.risk_level,
        "details": {
            "probability":  last_pred.sepsis_probability,
            "top_features": enrich_top_features(last_pred.top_features),
            "vitals": {
                "heart_rate":       last_obs.heart_rate       if last_obs else None,
                "systolic_bp":      last_obs.systolic_bp      if last_obs else None,
                "diastolic_bp":     last_obs.diastolic_bp     if last_obs else None,
                "temperature":      last_obs.temperature      if last_obs else None,
                "spo2":             last_obs.spo2             if last_obs else None,
                "respiratory_rate": last_obs.respiratory_rate if last_obs else None,
                "wbc":              last_obs.wbc              if last_obs else None,
                "creatinine":       last_obs.creatinine       if last_obs else None,
                "lactate":          last_obs.lactate          if last_obs else None,
                "glucose":          last_obs.glucose          if last_obs else None,
                "platelets":        last_obs.platelets        if last_obs else None,
            } if last_obs else {}
        }
    })

    events.sort(key=lambda x: x["time"])

    recommendations = []
    if last_pred.sepsis_probability >= 0.8:
        recommendations.append("Immediate sepsis protocol activation recommended")
        recommendations.append("Repeat lactate measurement within 2 hours")
        recommendations.append("Blood cultures before antibiotic administration")
    elif last_pred.sepsis_probability >= 0.6:
        recommendations.append("Monitor oxygen saturation closely")
        recommendations.append("Reassess hemodynamic status every 30 minutes")
        recommendations.append("Continue sepsis indicator monitoring")
    else:
        recommendations.append("Continue routine ICU monitoring")
        recommendations.append("Reassess sepsis indicators every 2 hours")

    if last_obs and last_obs.spo2 and last_obs.spo2 < 94:
        recommendations.append("SpO₂ below threshold — consider oxygen supplementation")
    if last_obs and last_obs.lactate and last_obs.lactate > 2:
        recommendations.append("Elevated lactate — monitor tissue perfusion")

    max_pred   = max(predictions, key=lambda p: p.sepsis_probability)
    min_pred   = min(predictions, key=lambda p: p.sepsis_probability)
    total      = len(predictions)
    high_count = len([p for p in predictions if p.sepsis_probability >= 0.6])

    narrative = (
        f"Patient has been monitored with {total} readings. "
        f"Peak sepsis risk was {max_pred.sepsis_probability:.0%} recorded at "
        f"{max_pred.predicted_at.strftime('%d %b %H:%M')}. "
        f"Lowest risk was {min_pred.sepsis_probability:.0%}. "
        f"{high_count} readings ({high_count*100//total}%) were in the high-risk zone. "
        f"Current status is {last_pred.risk_level} at {last_pred.sepsis_probability:.0%}."
    )

    return {
        "events":          events,
        "recommendations": recommendations,
        "narrative":       narrative,
        "stats": {
            "total_readings":    total,
            "high_risk_count":   high_count,
            "peak_probability":  round(max_pred.sepsis_probability, 3),
            "peak_time":         max_pred.predicted_at.isoformat(),
            "current_probability": round(last_pred.sepsis_probability, 3),
            "current_risk":        last_pred.risk_level,
        }
    }