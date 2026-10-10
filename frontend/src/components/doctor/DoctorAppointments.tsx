/**
 * DoctorAppointments.tsx
 * =======================
 * Read-only section on the Doctor Dashboard showing the doctor's own
 * booked appointments. No create/edit — Admin owns appointment management.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { CalendarClock } from 'lucide-react'
import { getDoctorAppointments } from '../../services/doctorApi'
import type { DoctorAppointment } from '../../types/doctor'

const POLL_MS = 60_000

interface Props {
  /** Bump this (e.g. from a WS event) to trigger an immediate refetch. */
  refreshSignal?: number
}

function statusColor(status: string) {
  if (status === 'SCHEDULED') return 'bg-blue-50 text-blue-600'
  if (status === 'COMPLETED') return 'bg-green-50 text-green-600'
  if (status === 'CANCELLED') return 'bg-gray-100 text-gray-500'
  if (status === 'NO_SHOW') return 'bg-red-50 text-red-600'
  return 'bg-gray-100 text-gray-500'
}


export default function DoctorAppointments({ refreshSignal }: Props) {
  const [appointments, setAppointments] = useState<DoctorAppointment[]>([])
  const [loading, setLoading] = useState(true)
  const abortRef = useRef<AbortController | null>(null)

  const fetch = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = new AbortController()
    getDoctorAppointments()
      .then((data: DoctorAppointment[]) => {
        setAppointments(data)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])


  useEffect(() => {
    fetch()
    const id = setInterval(fetch, POLL_MS)
    return () => {
      clearInterval(id)
      abortRef.current?.abort()
    }
  }, [fetch])

  // Phase 6 — an "appointment" event (once Phase 8 starts publishing them)
  // triggers an immediate refetch instead of waiting for the 60s poll.
  useEffect(() => {
    if (refreshSignal !== undefined) fetch()
  }, [refreshSignal, fetch])

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center gap-2 mb-4">
        <CalendarClock size={16} className="text-blue-600" />
        <h2 className="font-semibold text-gray-700">My Appointments</h2>
      </div>

      {loading ? (
        <p className="text-sm text-gray-400">Loading appointments…</p>
      ) : appointments.length === 0 ? (
        <p className="text-sm text-gray-400">No booked appointments.</p>
      ) : (
        <div className="space-y-2">
          {appointments.map(a => (
            <div
              key={a.id}
              className="flex items-center justify-between text-sm border border-gray-100 rounded-lg px-3 py-2"
            >
              <div>
                <p className="font-medium text-gray-700">{a.patient_name}</p>
                <p className="text-xs text-gray-400">Bed {a.bed_number} · {a.date} · {a.time}</p>
              </div>
              <span className={`text-xs px-2 py-1 rounded-full ${statusColor(a.status)}`}>
                {a.status}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}