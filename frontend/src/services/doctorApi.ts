/**
 * doctorApi.ts
 * ============
 * All HTTP calls for the Doctor Dashboard.
 * Shares the same axios base instance used by the Admin dashboard so the
 * baseURL stays in one place (../api/index.ts).
 */

import { apiClient as api, getAuthToken } from '../api/client'
import type { InstructionCreatePayload } from '../types/doctor'

// ─── Patient list ──────────────────────────────────────────────────────────
export const getDoctorPatients = () =>
  api.get('/doctor/patients').then(r => r.data)

// ─── Single patient detail ─────────────────────────────────────────────────
export const getDoctorPatient = (patientId: string) =>
  api.get(`/doctor/patient/${patientId}`).then(r => r.data)

// ─── Risk timeline ─────────────────────────────────────────────────────────
export const getDoctorTimeline = (patientId: string) =>
  api.get(`/doctor/patient/${patientId}/timeline`).then(r => r.data)

// ─── 24-hour report ────────────────────────────────────────────────────────
export const getDoctorReport = (patientId: string) =>
  api.get(`/doctor/patient/${patientId}/report`).then(r => r.data)

// ─── AI / SHAP factors ────────────────────────────────────────────────────
export const getDoctorFactors = (patientId: string) =>
  api.get(`/doctor/patient/${patientId}/factors`).then(r => r.data)

// ─── Open alerts (REST fallback / initial load) ────────────────────────────
export const getDoctorAlerts = () =>
  api.get('/doctor/alerts').then(r => r.data)

// ─── WebSocket URL ────────────────────────────────────────────────────────
// The doctor alerts WS is DOCTOR/ADMIN-only server-side; since browsers can't
// set an Authorization header on a WebSocket handshake, the JWT is passed as
// a query param instead. Call this (rather than a static string) so it
// always reflects the current token.
export const getDoctorAlertsWsUrl = () =>
  `ws://localhost:8000/api/doctor/ws/alerts?token=${encodeURIComponent(getAuthToken() ?? '')}`

// ─── Instructions ───────────────────────────────────────────────────────────
export const sendPatientInstruction = (patientId: string, payload: InstructionCreatePayload) =>
  api.post(`/doctor/patient/${patientId}/instruction`, payload).then(r => r.data)

export const sendBroadcastMessage = (payload: InstructionCreatePayload) =>
  api.post('/doctor/broadcast', payload).then(r => r.data)

// ─── Appointments (read-only) ────────────────────────────────────────────────
export const getDoctorAppointments = () =>
  api.get('/doctor/appointments').then(r => r.data)