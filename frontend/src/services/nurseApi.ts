/**
 * nurseApi.ts
 * ===========
 * All HTTP calls for the Nurse Dashboard. Shares the same axios base
 * instance as the Admin/Doctor dashboards (../api/client).
 */

import { apiClient as api } from '../api/client'
import type { NurseInstructionCreatePayload } from '../types/nurse'

// ─── Patient list ──────────────────────────────────────────────────────────
export const getNursePatients = () =>
  api.get('/nurse/patients').then(r => r.data)

// ─── Instruction inbox ───────────────────────────────────────────────────────
export const getNurseInstructions = () =>
  api.get('/nurse/instructions').then(r => r.data)

export const markInstructionRead = (instructionId: string) =>
  api.patch(`/nurse/instructions/${instructionId}/read`).then(r => r.data)

// ─── Send message to a doctor or admin ──────────────────────────────────────
export const sendNurseInstruction = (payload: NurseInstructionCreatePayload) =>
  api.post('/nurse/instructions', payload).then(r => r.data)