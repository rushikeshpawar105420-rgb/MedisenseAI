/**
 * DoctorDashboard.tsx
 * ====================
 * Route: /doctor/dashboard
 *
 * Displays all active patients sorted by risk score DESC.
 * Auto-refreshes every 30 seconds via useDoctorPatients.
 * Real-time alert notifications via useDoctorAlerts (WebSocket / polling).
 */

import { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Activity, Users, AlertTriangle, Wifi, WifiOff } from 'lucide-react'

import { useState } from 'react'
import { useDoctorPatients } from '../../hooks/useDoctorPatients'
import { useDoctorAlerts }   from '../../hooks/useDoctorAlerts'
import { useDashboardEvents } from '../../hooks/useDashboardEvents'
import DoctorPatientTable    from '../../components/doctor/DoctorPatientTable'
import DoctorAlertPopup      from '../../components/doctor/DoctorAlertPopup'
import DoctorAppointments    from '../../components/doctor/DoctorAppointments'
import BroadcastMessageModal from '../../components/doctor/BroadcastMessageModal'
import UserBadge             from '../../components/UserBadge'

// ── Stat card ──────────────────────────────────────────────────────────────
function StatCard({
  label, value, color, icon,
}: {
  label: string
  value: number | string
  color: string
  icon?: React.ReactNode
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 flex items-center gap-3">
      {icon && <div className={`${color} opacity-80`}>{icon}</div>}
      <div>
        <p className="text-xs text-gray-400">{label}</p>
        <p className={`text-2xl font-bold mt-0.5 ${color}`}>{value}</p>
      </div>
    </div>
  )
}

// ── Page ───────────────────────────────────────────────────────────────────
export default function DoctorDashboard() {
  const navigate = useNavigate()
  const [showBroadcastModal, setShowBroadcastModal] = useState(false)


  const { patients, loading, error, refetch: refetchPatients } = useDoctorPatients()
  const {
    alerts, newAlert, clearNewAlert, badgeCount, wsConnected,
  } = useDoctorAlerts()

  // Phase 6 — cross-dashboard sync: an Admin patient_status change or a
  // new instruction refetches immediately instead of waiting up to 30s.
  const [apptRefreshSignal, setApptRefreshSignal] = useState(0)
  useDashboardEvents((event) => {
    if (event.event === 'patient_status') refetchPatients()
    if (event.event === 'appointment') setApptRefreshSignal(s => s + 1)
  })

  const stats = useMemo(() => ({
    total:    patients.length,
    critical: patients.filter(p => p.current_risk_level === 'CRITICAL').length,
    high:     patients.filter(p => p.current_risk_level === 'HIGH').length,
    medium:   patients.filter(p => p.current_risk_level === 'MEDIUM').length,
    low:      patients.filter(p => p.current_risk_level === 'LOW').length,
  }), [patients])

  return (
    <div className="min-h-screen bg-gray-50">

      {/* ── Header ── */}
      <div className="bg-white border-b border-gray-200 px-6 py-4 sticky top-0 z-30">
        <div className="flex justify-between items-center max-w-7xl mx-auto">
          <div className="flex items-center gap-3">
            <Activity className="text-blue-600" size={24} />
            <div>
              <h1 className="text-lg font-bold text-gray-800">Doctor Dashboard</h1>
              <p className="text-xs text-gray-400">MediSense AI · ICU Intelligence Platform</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <UserBadge />
            {/* WS connection indicator */}
            <span
              className={`flex items-center gap-1 text-xs px-2 py-1 rounded-full ${
                wsConnected
                  ? 'bg-green-50 text-green-600'
                  : 'bg-gray-100 text-gray-400'
              }`}
              title={wsConnected ? 'Real-time alerts active' : 'Polling mode'}
            >
              {wsConnected ? <Wifi size={11} /> : <WifiOff size={11} />}
              {wsConnected ? 'Live' : 'Polling'}
            </span>

            {/* Broadcast message */}
            <button
              onClick={() => setShowBroadcastModal(true)}
              className="text-xs text-gray-500 hover:text-gray-700 px-3 py-2 rounded-lg border border-gray-200 hover:bg-gray-50"
            >
              Broadcast
            </button>

            {/* Navigate to Admin */}
            <button
              onClick={() => navigate('/')}
              className="text-xs text-gray-500 hover:text-gray-700 px-3 py-2 rounded-lg border border-gray-200 hover:bg-gray-50"
            >
              Admin View
            </button>

            {/* Alert bell with history */}
            <DoctorAlertPopup
              newAlert={newAlert}
              onDismiss={clearNewAlert}
              alerts={alerts}
              badgeCount={badgeCount}
            />
          </div>
        </div>
      </div>

      {/* ── Body ── */}
      <div className="max-w-7xl mx-auto px-6 py-6 space-y-6">

        {/* Stats row */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <StatCard label="Total Patients" value={stats.total}
            color="text-blue-600" icon={<Users size={20} />} />
          <StatCard label="Critical"        value={stats.critical}
            color="text-red-600"    icon={<AlertTriangle size={20} />} />
          <StatCard label="High Risk"       value={stats.high}
            color="text-orange-500" />
          <StatCard label="Medium Risk"     value={stats.medium}
            color="text-yellow-600" />
          <StatCard label="Low Risk"        value={stats.low}
            color="text-green-600" />
        </div>

        {/* Patient table */}
        {loading ? (
          <div className="bg-white rounded-xl border border-gray-200 py-16 text-center">
            <Activity className="mx-auto text-blue-400 mb-3 animate-pulse" size={32} />
            <p className="text-gray-400">Loading patients…</p>
          </div>
        ) : error ? (
          <div className="bg-red-50 border border-red-200 rounded-xl py-8 text-center">
            <p className="text-red-600 font-medium">{error}</p>
            <p className="text-red-400 text-sm mt-1">Check backend connection and retry.</p>
          </div>

        ) : (
          <DoctorPatientTable patients={patients} />
        )}

        <p className="text-xs text-gray-400 text-center">
          Patient list auto-refreshes every 30 seconds · sorted by risk score DESC
        </p>

        {/* Appointments (read-only) */}
        <DoctorAppointments refreshSignal={apptRefreshSignal} />
      </div>

      {showBroadcastModal && (
        <BroadcastMessageModal onClose={() => setShowBroadcastModal(false)} />
      )}
    </div>
  )
}