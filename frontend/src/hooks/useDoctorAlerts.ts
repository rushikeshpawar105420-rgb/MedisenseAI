/**
 * useDoctorAlerts.ts
 * ==================
 * Connects to the Doctor Alerts WebSocket for real-time push notifications.
 * Falls back to REST polling every 30 s if WebSocket is unavailable.
 *
 * The hook exposes:
 *   • alerts        — current open alert list
 *   • newAlert      — the most recent pushed HIGH/CRITICAL alert (for toast)
 *   • clearNewAlert — call after displaying the toast
 *   • badgeCount    — unread HIGH/CRITICAL count
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { getDoctorAlerts, getDoctorAlertsWsUrl } from '../services/doctorApi'
import type { DoctorAlert } from '../types/doctor'

interface UseAlertsResult {
  alerts: DoctorAlert[]
  newAlert: DoctorAlert | null
  clearNewAlert: () => void
  badgeCount: number
  wsConnected: boolean
}

const POLL_INTERVAL_MS = 30_000
const WS_RECONNECT_DELAY_MS = 5_000

export function useDoctorAlerts(): UseAlertsResult {
  const [alerts, setAlerts]         = useState<DoctorAlert[]>([])
  const [newAlert, setNewAlert]     = useState<DoctorAlert | null>(null)
  const [wsConnected, setWsConn]    = useState(false)
  const wsRef                       = useRef<WebSocket | null>(null)
  const pollRef                     = useRef<ReturnType<typeof setInterval> | null>(null)
  const reconnectRef                = useRef<ReturnType<typeof setTimeout> | null>(null)

  const clearNewAlert = useCallback(() => setNewAlert(null), [])

  // ── REST fallback ──────────────────────────────────────────────────────
  const startPolling = useCallback(() => {
    const doFetch = () =>
      getDoctorAlerts()
        .then((data: DoctorAlert[]) => setAlerts(data))
        .catch(() => {})
    doFetch()
    if (!pollRef.current) {
      pollRef.current = setInterval(doFetch, POLL_INTERVAL_MS)
    }
  }, [])

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  // ── WebSocket ──────────────────────────────────────────────────────────
  const connectWS = useCallback(() => {
    // Don't open duplicate connections
    if (wsRef.current && wsRef.current.readyState <= WebSocket.OPEN) return

    try {
      const ws = new WebSocket(getDoctorAlertsWsUrl())
      wsRef.current = ws

      ws.onopen = () => {
        setWsConn(true)
        stopPolling() // WS is up — stop REST fallback
      }

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data as string)
          if (msg.event === 'snapshot') {
            setAlerts(msg.alerts as DoctorAlert[])
          } else if (msg.event === 'new_alert') {
            const a = msg.alert as DoctorAlert
            setAlerts(prev => [a, ...prev])
            setNewAlert(a) // triggers toast in UI
          }
        } catch {
          // malformed frame — ignore
        }
      }

      ws.onerror = () => {
        setWsConn(false)
        startPolling() // WS failed — fall back to polling
      }

      ws.onclose = () => {
        setWsConn(false)
        startPolling() // use polling while we wait
        // Schedule reconnect
        reconnectRef.current = setTimeout(() => {
          wsRef.current = null
          connectWS()
        }, WS_RECONNECT_DELAY_MS)
      }
    } catch {
      // WebSocket constructor failed (e.g. test env) — use polling
      startPolling()
    }
  }, [startPolling, stopPolling])

  useEffect(() => {
    connectWS()
    return () => {
      stopPolling()
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [connectWS, stopPolling])

  const badgeCount = alerts.filter(
    a => a.severity === 'HIGH' || a.severity === 'CRITICAL'
  ).length

  return { alerts, newAlert, clearNewAlert, badgeCount, wsConnected }
}