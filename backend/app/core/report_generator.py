"""
Final Report Generator (Phase 7)
==================================
Builds a self-contained PDF summary of a released patient's full stay —
predictions, alerts, and care-team instructions — written in plain
clinical language, with no SHAP/feature-vector internals, so "another
hospital could understand even without access to MediSense AI itself."
"""

from __future__ import annotations

import io
import os
from datetime import datetime, timezone
from typing import List, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from app.db.models.patient import Patient
from app.db.models.prediction import Prediction
from app.db.models.alert import Alert
from app.db.models.instruction import Instruction
from app.core import file_storage


def _fmt(dt) -> str:
    if dt is None:
        return "—"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def build_final_report(db, patient: Patient) -> Tuple[bytes, str]:
    """Returns (pdf_bytes, suggested_file_name)."""
    predictions: List[Prediction] = (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient.id)
        .order_by(Prediction.predicted_at.asc())
        .all()
    )
    alerts: List[Alert] = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id)
        .order_by(Alert.created_at.asc())
        .all()
    )
    instructions: List[Instruction] = (
        db.query(Instruction)
        .filter(Instruction.patient_id == patient.id)
        .order_by(Instruction.created_at.asc())
        .all()
    )

    styles = getSampleStyleSheet()
    h1, h2, body = styles["Heading1"], styles["Heading2"], styles["BodyText"]
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.grey)

    story = []
    story.append(Paragraph("MediSense AI — Patient Discharge / Transfer Summary", h1))
    story.append(Paragraph(
        "Generated automatically on release. This document summarizes the patient's "
        "full monitored stay in plain clinical terms and does not require access to "
        "the MediSense AI platform to interpret.",
        small,
    ))
    story.append(Spacer(1, 0.25 * inch))

    # ── Identity / admission / release ──────────────────────────────────
    story.append(Paragraph("Patient Summary", h2))
    identity_rows = [
        ["Patient code", patient.patient_code],
        ["Name", patient.name],
        ["Age / Gender", f"{patient.age} / {patient.gender}"],
        ["Ward / Bed", f"{patient.ward} / {patient.bed_number}"],
        ["Diagnosis / Admission notes", patient.diagnosis or "—"],
        ["Admitted at", _fmt(patient.admitted_at)],
        ["Released at", _fmt(patient.released_at)],
        ["Final status", patient.status.value],
    ]
    t = Table(identity_rows, colWidths=[2.0 * inch, 4.3 * inch])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.25 * inch))

    # ── Risk trajectory ──────────────────────────────────────────────────
    story.append(Paragraph("Sepsis Risk Trajectory", h2))
    if not predictions:
        story.append(Paragraph("No risk assessments were recorded during this stay.", body))
    else:
        story.append(Paragraph(
            f"{len(predictions)} risk assessment(s) recorded between "
            f"{_fmt(predictions[0].predicted_at)} and {_fmt(predictions[-1].predicted_at)}.",
            body,
        ))
        peak = max(predictions, key=lambda p: p.sepsis_probability)
        story.append(Paragraph(
            f"Peak risk: {peak.sepsis_probability * 100:.1f}% ({peak.risk_level}) "
            f"at {_fmt(peak.predicted_at)}.",
            body,
        ))
        rows = [["Time", "Risk Level", "Probability"]]
        for p in predictions[-20:]:
            rows.append([_fmt(p.predicted_at), p.risk_level, f"{p.sepsis_probability * 100:.1f}%"])
        t = Table(rows, colWidths=[2.2 * inch, 1.8 * inch, 1.8 * inch])
        t.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ]))
        story.append(t)
        if len(predictions) > 20:
            story.append(Paragraph(
                f"(Showing the most recent 20 of {len(predictions)} total assessments.)", small
            ))
    story.append(Spacer(1, 0.25 * inch))

    # ── Alerts ───────────────────────────────────────────────────────────
    story.append(Paragraph("Clinical Alerts", h2))
    if not alerts:
        story.append(Paragraph("No alerts were raised during this stay.", body))
    else:
        rows = [["Time", "Severity", "Message", "Status"]]
        for a in alerts:
            rows.append([_fmt(a.created_at), a.severity, a.message, a.status])
        t = Table(rows, colWidths=[1.6 * inch, 1.0 * inch, 2.6 * inch, 1.0 * inch])
        t.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dc2626")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(t)
    story.append(Spacer(1, 0.25 * inch))

    # ── Instructions / care-team communication ──────────────────────────
    story.append(Paragraph("Care Team Instructions", h2))
    if not instructions:
        story.append(Paragraph("No care-team instructions were logged for this patient.", body))
    else:
        rows = [["Time", "To", "Message"]]
        for i in instructions:
            rows.append([_fmt(i.created_at), i.recipient_role or "—", i.message])
        t = Table(rows, colWidths=[1.6 * inch, 1.0 * inch, 3.6 * inch])
        t.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16a34a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(t)

    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(f"End of summary — generated {_fmt(datetime.now(timezone.utc))}.", small))

    os.makedirs(file_storage.STORAGE_ROOT, exist_ok=True)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title=f"Final Report — {patient.patient_code}")
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    file_name = f"final_report_{patient.patient_code}.pdf"
    return pdf_bytes, file_name