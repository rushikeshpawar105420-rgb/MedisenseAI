/**
 * adminApi.ts
 * ===========
 * All HTTP calls for the Admin Dashboard.
 * Shares the same axios base instance used by the Admin/Nurse and Doctor
 * dashboards so the baseURL and auth header stay in one place (api/client.ts).
 */

import { apiClient as api } from '../api/client'
import type {
  AdminAlert,
  AdminPatient,
  AdmitPatientPayload,
  CreateStaffPayload,
  DoctorAssignment,
  NurseAssignment,
  PatientDocument,
  ReleaseStatus,
  StaffMember,
  WardAllocation,
} from '../types/admin'

// ─── Admit / Release / central patient visibility ──────────────────────────
export const admitPatient = (payload: AdmitPatientPayload): Promise<AdminPatient> =>
  api.post('/admin/patients/admit', payload).then(r => r.data)

export const releasePatient = (patientId: string, status: ReleaseStatus): Promise<AdminPatient> =>
  api.post(`/admin/patients/${patientId}/release`, { status }).then(r => r.data)

export const getAllPatients = (status?: string): Promise<AdminPatient[]> =>
  api.get('/admin/patients', { params: status ? { status } : {} }).then(r => r.data)

export const getWardAllocation = (): Promise<WardAllocation[]> =>
  api.get('/admin/wards').then(r => r.data)

// ─── Patient documents (Phase 7) ────────────────────────────────────────────
export const uploadPatientDocument = (
  patientId: string,
  file: File,
  documentType: string,
  notes?: string
): Promise<PatientDocument> => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('document_type', documentType)
  if (notes) formData.append('notes', notes)
  return api.post(`/admin/patients/${patientId}/documents`, formData).then(r => r.data)
}

export const getPatientDocuments = (patientId: string): Promise<PatientDocument[]> =>
  api.get(`/admin/patients/${patientId}/documents`).then(r => r.data)

export const downloadPatientDocument = async (
  patientId: string,
  documentId: string,
  fileName: string
) => {
  const response = await api.get(
    `/admin/patients/${patientId}/documents/${documentId}/download`,
    { responseType: 'blob' }
  )
  const url = window.URL.createObjectURL(new Blob([response.data]))
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}
// ─── Doctor / nurse account management ─────────────────────────────────────
export const getDoctors = (): Promise<StaffMember[]> =>
  api.get('/admin/doctors').then(r => r.data)

export const createDoctor = (payload: CreateStaffPayload): Promise<StaffMember> =>
  api.post('/admin/doctors', payload).then(r => r.data)

export const getNurses = (): Promise<StaffMember[]> =>
  api.get('/admin/nurses').then(r => r.data)

export const createNurse = (payload: CreateStaffPayload): Promise<StaffMember> =>
  api.post('/admin/nurses', payload).then(r => r.data)

// ─── Assignment management ──────────────────────────────────────────────────
export const getDoctorAssignments = (activeOnly = true): Promise<DoctorAssignment[]> =>
  api.get('/admin/assignments/doctor-patient', { params: { active_only: activeOnly } }).then(r => r.data)

export const assignDoctorToPatient = (doctorId: string, patientId: string): Promise<DoctorAssignment> =>
  api.post('/admin/assignments/doctor-patient', { doctor_id: doctorId, patient_id: patientId }).then(r => r.data)

export const unassignDoctorFromPatient = (assignmentId: string): Promise<DoctorAssignment> =>
  api.delete(`/admin/assignments/doctor-patient/${assignmentId}`).then(r => r.data)

export const getNurseAssignments = (activeOnly = true): Promise<NurseAssignment[]> =>
  api.get('/admin/assignments/nurse-ward', { params: { active_only: activeOnly } }).then(r => r.data)

export const assignNurseToWard = (nurseId: string, ward: string): Promise<NurseAssignment> =>
  api.post('/admin/assignments/nurse-ward', { nurse_id: nurseId, ward }).then(r => r.data)

export const unassignNurseFromWard = (assignmentId: string): Promise<NurseAssignment> =>
  api.delete(`/admin/assignments/nurse-ward/${assignmentId}`).then(r => r.data)

// ─── System-wide alerts ──────────────────────────────────────────────────────
export const getAllAlerts = (status?: string): Promise<AdminAlert[]> =>
  api.get('/admin/alerts', { params: status ? { status } : {} }).then(r => r.data)