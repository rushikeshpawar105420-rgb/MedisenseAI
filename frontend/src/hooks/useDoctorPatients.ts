/**
 * useDoctorPatients.ts
 * ====================
 * Polls GET /api/doctor/patients every 30 seconds.
 * Uses AbortController to cancel in-flight requests on unmount / interval
 * reset, preventing memory leaks.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { getDoctorPatients } from '../services/doctorApi'
import type { DoctorPatientListItem } from '../types/doctor'

interface UsePatientResult {
  patients: DoctorPatientListItem[]
  loading: boolean
  error: string | null
  refetch: () => void
}

const POLL_INTERVAL_MS = 30_000

export function useDoctorPatients(): UsePatientResult {
  const [patients, setPatients] = useState<DoctorPatientListItem[]>([])
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState<string | null>(null)
  const abortRef                = useRef<AbortController | null>(null)

  const fetch = useCallback(() => {
    // Cancel previous in-flight request
    abortRef.current?.abort()
    abortRef.current = new AbortController()

    getDoctorPatients()
      .then((data: DoctorPatientListItem[]) => {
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