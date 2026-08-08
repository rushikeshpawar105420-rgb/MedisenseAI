/**
 * types/doctor.ts
 * ===============
 * TypeScript interfaces for the Doctor Dashboard.
 * Mirrors the backend Pydantic schemas in app/schemas/doctor.py.
 */

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'

export interface DoctorPatientListItem {
  id: string
  patient_code: string
  name: string
  age: number
  gender: string
  ward: string
  bed_number: string
  diagnosis: string | null
  status: string
  admitted_at: string

  // enriched from predictions
  current_risk_score: number | null  // 0-100
  current_risk_level: RiskLevel | null
  avg_risk_24h: number | null        // 0-100
  last_updated: string | null
}

export interface DoctorPatientDetail extends DoctorPatientListItem {}

export interface DoctorTimelinePoint {
  time: string
  probability: number
  risk_level: string
}

export interface DoctorAlert {
  id: string
  patient_id: string
  patient_name: string
  bed_number: string
  alert_type: string
  severity: string
  message: string
  status: string
  acknowledged_by: string | null
  acknowledged_at: string | null
  created_at: string
}

export interface TopFeature {
  raw_feature_name: string
  clinical_name: string
  unit: string
  normal_range: string
  value: number
  shap_impact: number
  direction: string
  is_abnormal: boolean
}