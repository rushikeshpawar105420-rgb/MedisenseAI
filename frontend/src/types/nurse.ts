/**
 * types/nurse.ts
 * ===============
 * TypeScript interfaces for the Nurse Dashboard.
 * Mirrors the backend Pydantic schemas in app/schemas/nurse.py.
 */

export type NurseRecipientRole = 'DOCTOR' | 'ADMIN'

export interface NursePatientListItem {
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

  current_risk_score: number | null   // 0-100
  current_risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | null
  avg_risk_24h: number | null         // 0-100
  last_updated: string | null
}

export interface NurseInstruction {
  id: string
  sender_id: string | null
  sender_name: string | null
  recipient_role: string | null
  patient_id: string | null
  patient_name: string | null
  message: string
  read_at: string | null
  created_at: string
}

export interface NurseInstructionCreatePayload {
  message: string
  recipient_role: NurseRecipientRole
  patient_id?: string | null
}