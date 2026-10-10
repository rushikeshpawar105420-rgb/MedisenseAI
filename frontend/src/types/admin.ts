/**
 * types/admin.ts
 * ===============
 * TypeScript interfaces for the Admin Dashboard.
 * Mirrors the backend Pydantic schemas in app/schemas/admin.py.
 */

export interface AdminPatient {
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
  admitted_by: string | null
  released_by: string | null
  released_at: string | null
  created_at: string
  final_report_document_id: string | null
}

export interface PatientDocument {
  id: string
  patient_id: string
  uploaded_by: string | null
  document_type: string
  file_name: string
  notes: string | null
  uploaded_at: string
}

export interface AdmitPatientPayload {
  name: string
  age: number
  gender: string
  ward: string
  bed_number: string
  diagnosis?: string
  patient_code?: string
}

export type ReleaseStatus = 'DISCHARGED' | 'DECEASED' | 'TRANSFERRED'

export interface WardPatientSummary {
  id: string
  patient_code: string
  name: string
  bed_number: string
}

export interface WardAllocation {
  ward: string
  beds_occupied: number
  patients: WardPatientSummary[]
}

export interface StaffMember {
  id: string
  email: string
  full_name: string
  role: 'DOCTOR' | 'NURSE' | 'ADMIN'
  ward: string | null
  is_active: boolean
}

export interface CreateStaffPayload {
  email: string
  full_name: string
  password: string
  ward?: string
}

export interface DoctorAssignment {
  id: string
  doctor_id: string
  doctor_name: string
  patient_id: string
  patient_name: string
  assigned_at: string
  unassigned_at: string | null
  is_active: boolean
}

export interface NurseAssignment {
  id: string
  nurse_id: string
  nurse_name: string
  ward: string
  assigned_at: string
  unassigned_at: string | null
  is_active: boolean
}

export interface AdminAlert {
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