export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'

export interface Patient {
  id: string
  patient_code: string
  name: string
  age: number
  gender: string
  ward: string
  bed_number: string
  diagnosis: string
  status: string
  admitted_at: string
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

export interface Prediction {
  id: string
  patient_id: string
  sepsis_probability: number
  risk_level: RiskLevel
  top_features: TopFeature[]
  model_version: string
  predicted_at: string
}

export interface TimelinePoint {
  time: string
  probability: number
  risk_level: string
}

export interface ICUAlert {
  id: string
  patient_id: string
  alert_type: string
  severity: string
  message: string
  status: string
  acknowledged_by: string | null
  acknowledged_at: string | null
  created_at: string
}