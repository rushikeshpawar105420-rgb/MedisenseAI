/**
 * DoctorAlertPopup.tsx
 * =====================
 * Real-time alert notification system:
 *   • Toast popup for each new HIGH/CRITICAL alert.
 *   • Sound alert (uses browser AudioContext API — graceful no-op if unavailable).
 *   • Alert badge counter in the header.
 *   • Alert history drawer (slide-in panel).
 *
 * Props:
 *   newAlert     — latest pushed alert from useDoctorAlerts (or null)
 *   onDismiss    — clears newAlert in parent
 *   alerts       — full alert history list
 *   badgeCount   — unread HIGH/CRITICAL count
 */

import { useEffect, useRef, useState } from 'react'
import { Bell, X, AlertTriangle, CheckCircle, ChevronDown, ChevronUp } from 'lucide-react'
import type { DoctorAlert } from '../../types/doctor'

// ── Sound helper ──────────────────────────────────────────────────────────
function playAlertSound(severity: string) {
  try {
    const ctx = new (window.AudioContext || (window as any).webkitAudioContext)()
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()

    osc.connect(gain)
    gain.connect(ctx.destination)

    osc.type = 'sine'
    osc.frequency.value = severity === 'CRITICAL' ? 880 : 660
    gain.gain.setValueAtTime(0.3, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5)

    osc.start(ctx.currentTime)
    osc.stop(ctx.currentTime + 0.5)
  } catch {
    // AudioContext not available (test environments, etc.) — silent fail
  }
}

// ── Toast ─────────────────────────────────────────────────────────────────
interface ToastProps {
  alert: DoctorAlert
  onClose: () => void
}

function AlertToast({ alert, onClose }: ToastProps) {
  const isCritical = alert.severity === 'CRITICAL'
  const bg = isCritical ? 'bg-red-600' : 'bg-orange-500'

  return (
    <div
      className={`fixed top-4 right-4 z-50 ${bg} text-white rounded-xl shadow-2xl p-4 max-w-sm
        animate-in slide-in-from-right duration-300`}
      role="alert"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle size={20} className="flex-shrink-0 mt-0.5" />
        <div className="flex-1">
          <p className="font-bold text-sm">
            {isCritical ? '🚨 CRITICAL ALERT' : '⚠️ HIGH RISK ALERT'}
          </p>
          <p className="text-sm mt-1 opacity-90">
            Bed <strong>{alert.bed_number}</strong> — {alert.patient_name}
          </p>
          <p className="text-xs mt-1 opacity-80">{alert.message}</p>
        </div>
        <button onClick={onClose} className="opacity-70 hover:opacity-100">
          <X size={16} />
        </button>
      </div>
    </div>
  )
}

// ── Severity badge ─────────────────────────────────────────────────────────
function SeverityChip({ severity }: { severity: string }) {
  const map: Record<string, string> = {
    CRITICAL: 'bg-red-100 text-red-700 border border-red-200',
    HIGH:     'bg-orange-100 text-orange-700 border border-orange-200',
    MEDIUM:   'bg-yellow-100 text-yellow-700 border border-yellow-200',
    LOW:      'bg-green-100 text-green-700 border border-green-200',
  }
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${map[severity] ?? map.LOW}`}>
      {severity}
    </span>
  )
}

// ── Main exported component ────────────────────────────────────────────────
interface Props {
  newAlert: DoctorAlert | null
  onDismiss: () => void
  alerts: DoctorAlert[]
  badgeCount: number
}

export default function DoctorAlertPopup({ newAlert, onDismiss, alerts, badgeCount }: Props) {
  const [showHistory, setShowHistory] = useState(false)
  const prevAlertId = useRef<string | null>(null)

  // Play sound + show toast only once per new alert
  useEffect(() => {
    if (newAlert && newAlert.id !== prevAlertId.current) {
      prevAlertId.current = newAlert.id
      playAlertSound(newAlert.severity)
      // Auto-dismiss toast after 8 seconds
      const t = setTimeout(onDismiss, 8000)
      return () => clearTimeout(t)
    }
  }, [newAlert, onDismiss])

  function formatTime(iso: string) {
    const s = iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z'
    return new Date(s).toLocaleString('en-IN', {
      day: '2-digit', month: 'short',
      hour: '2-digit', minute: '2-digit', hour12: true,
    })
  }

  return (
    <>
      {/* Toast notification */}
      {newAlert && (
        <AlertToast alert={newAlert} onClose={onDismiss} />
      )}

      {/* Alert history toggle button (sits in the header area) */}
      <div className="relative">
        <button
          onClick={() => setShowHistory(v => !v)}
          className="relative flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm hover:bg-gray-50 transition-colors"
        >
          <Bell size={16} />
          Alerts
          {badgeCount > 0 && (
            <span className="absolute -top-1.5 -right-1.5 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center animate-pulse">
              {badgeCount > 99 ? '99+' : badgeCount}
            </span>
          )}
          {showHistory
            ? <ChevronUp size={14} className="ml-1" />
            : <ChevronDown size={14} className="ml-1" />}
        </button>

        {/* Dropdown history panel */}
        {showHistory && (
          <div className="absolute right-0 top-full mt-2 w-96 bg-white border border-gray-200 rounded-xl shadow-xl z-40 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
              <h3 className="font-semibold text-gray-700 text-sm">Alert History</h3>
              <button onClick={() => setShowHistory(false)}>
                <X size={16} className="text-gray-400 hover:text-gray-600" />
              </button>
            </div>

            <div className="max-h-96 overflow-y-auto divide-y divide-gray-50">
              {alerts.length === 0 ? (
                <div className="py-8 text-center">
                  <CheckCircle size={24} className="mx-auto text-green-400 mb-2" />
                  <p className="text-sm text-gray-400">No open alerts</p>
                </div>
              ) : (
                alerts.map(a => (
                  <div key={a.id} className="px-4 py-3 hover:bg-gray-50">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-0.5">
                          <SeverityChip severity={a.severity} />
                          <span className="text-xs text-gray-400">Bed {a.bed_number}</span>
                        </div>
                        <p className="text-sm font-medium text-gray-700">{a.patient_name}</p>
                        <p className="text-xs text-gray-500 mt-0.5">{a.message}</p>
                      </div>
                      <p className="text-xs text-gray-300 flex-shrink-0">
                        {formatTime(a.created_at)}
                      </p>
                    </div>
                  </div>
                ))
              )}
            </div>

            {alerts.length > 0 && (
              <div className="px-4 py-2 border-t border-gray-100">
                <p className="text-xs text-gray-400 text-center">
                  {alerts.length} open alert{alerts.length !== 1 ? 's' : ''}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  )
}