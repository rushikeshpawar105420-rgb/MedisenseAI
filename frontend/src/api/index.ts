import { apiClient as api } from './client'

export const getPatients = () =>
  api.get('/patients/').then(r => r.data)

export const getPatient = (id: string) =>
  api.get('/patients/' + id).then(r => r.data)

export const getLatestPrediction = (patientId: string) =>
  api.get('/predictions/latest/' + patientId).then(r => r.data)

export const getTimeline = (patientId: string) =>
  api.get('/predictions/timeline/' + patientId).then(r => r.data)

export const get24hrReport = (patientId: string) =>
  api.get('/predictions/24hr-report/' + patientId).then(r => r.data)

export const getPatientJourney = (patientId: string) =>
  api.get('/predictions/journey/' + patientId).then(r => r.data)

export const getOpenAlerts = () =>
  api.get('/alerts/').then(r => r.data)

export const getPatientAlerts = (patientId: string) =>
  api.get('/alerts/patient/' + patientId).then(r => r.data)

export const acknowledgeAlert = (alertId: string, acknowledgedBy = 'Dr. User') =>
  api.patch('/alerts/' + alertId + '/acknowledge', { acknowledged_by: acknowledgedBy })

export const resolveAlert = (alertId: string) =>
  api.patch('/alerts/' + alertId + '/resolve')