/**
 * useNursePatients.ts
 * ====================
 * Polls GET /api/nurse/patients every 30 seconds.
 * Mirrors useDoctorPatients.ts (Phase 4).
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { getNursePatients } from '../services/nurseApi'
import type { NursePatientListItem } from '../types/nurse'

interface UseNursePatientsResult {
  patients: NursePatientListItem[]
  loading: boolean
  error: string | null
  refetch: () => void
}

const POLL_INTERVAL_MS = 30_000

export function useNursePatients(): UseNursePatientsResult {
  const [patients, setPatients] = useState<NursePatientListItem[]>([])
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState<string | null>(null)
  const abortRef                = useRef<AbortController | null>(null)

  const fetch = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = new AbortController()

    getNursePatients()
      .then((data: NursePatientListItem[]) => {
        setPatients(data)
        setLoading(false)
        setError(null)
      })
      .catch((err: Error) => {
        if (err.name !== 'CanceledError' && err.name !== 'AbortError') {
          setError('Failed to fetch patient list')
          setLoading(false)
        }
      })
  }, [])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, POLL_INTERVAL_MS)
    return () => {
      clearInterval(id)
      abortRef.current?.abort()
    }
  }, [fetch])

  return { patients, loading, error, refetch: fetch }
}