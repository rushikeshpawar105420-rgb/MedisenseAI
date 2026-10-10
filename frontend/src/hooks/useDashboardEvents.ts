/**
 * useDashboardEvents.ts
 * ======================
 * Phase 6. Shared, role-aware WebSocket client for the generalized
 * cross-dashboard event channel (GET /api/events/ws) — the same
 * connect/reconnect/token pattern proven by useDoctorAlerts.ts (Phase 4),
 * extended to Admin, Doctor and Nurse dashboards alike.
 *
 * This hook does not hold event data itself. Every dashboard already
 * polls its own REST endpoints (useNursePatients, useDoctorPatients,
 * DoctorAppointments, AdminOverview, etc.) — those polls double as the
 * offline / WS-down fallback, unchanged from before this phase. This
 * hook's only job is to call `onEvent` the instant an authorized event
 * is pushed, so the caller can trigger an immediate refetch instead of
 * waiting for the next poll tick.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { getAuthToken } from '../api/client'

export interface DashboardEvent {
  event: 'connected' | 'patient_status' | 'instruction' | 'appointment'
  patient_id?: string | null
  recipient_role?: string | null
  data?: unknown
}

interface UseDashboardEventsResult {
  wsConnected: boolean
}

const WS_RECONNECT_DELAY_MS = 5_000

function getEventsWsUrl() {
  return `ws://localhost:8000/api/events/ws?token=${encodeURIComponent(getAuthToken() ?? '')}`
}

export function useDashboardEvents(
  onEvent: (event: DashboardEvent) => void
): UseDashboardEventsResult {
  const [wsConnected, setWsConn] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Keep the latest callback without re-opening the socket on every render.
  const onEventRef = useRef(onEvent)
  onEventRef.current = onEvent

  const connectWS = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState <= WebSocket.OPEN) return

    try {
      const ws = new WebSocket(getEventsWsUrl())
      wsRef.current = ws

      ws.onopen = () => setWsConn(true)

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data as string) as DashboardEvent
          if (msg.event === 'connected') return
          onEventRef.current(msg)
        } catch {
          // malformed frame — ignore
        }
      }

      ws.onerror = () => setWsConn(false)

      ws.onclose = () => {
        setWsConn(false)
        reconnectRef.current = setTimeout(() => {
          wsRef.current = null
          connectWS()
        }, WS_RECONNECT_DELAY_MS)
      }
    } catch {
      setWsConn(false)
    }
  }, [])

  useEffect(() => {
    connectWS()
    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [connectWS])

  return { wsConnected }
}