/**
 * NurseDashboard.tsx
 * ===================
 * Route: /nurse/dashboard
 *
 * Dedicated Nurse route (Phase 5), split out from the shared Dashboard.tsx.
 * Reuses PatientCard as-is (Phase 0). Patient list is ward-scoped and
 * sorted highest-risk-first via /api/nurse/patients.
 */

import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Activity, Users, AlertTriangle, MessageSquarePlus } from 'lucide-react'
import { useNursePatients } from '../../hooks/useNursePatients'
import { useNurseInstructions } from '../../hooks/useNurseInstructions'
import { useDashboardEvents } from '../../hooks/useDashboardEvents'
import PatientCard from '../../components/PatientCard'
import InstructionInbox from '../../components/nurse/InstructionInbox'
import SendMessageModal from '../../components/nurse/SendMessageModal'
import UserBadge from '../../components/UserBadge'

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

export default function NurseDashboard() {
  const navigate = useNavigate()
  const [showMessageModal, setShowMessageModal] = useState(false)

  const { patients, loading, error, refetch: refetchPatients } = useNursePatients()
  const { instructions, unreadCount, markRead, refetch: refetchInstructions } = useNurseInstructions()

  // Phase 6 — cross-dashboard sync: an Admin patient_status change or a
  // new instruction refetches immediately instead of waiting for the next
  // poll tick.
  useDashboardEvents((event) => {
    if (event.event === 'patient_status') refetchPatients()
    if (event.event === 'instruction') refetchInstructions()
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
              <h1 className="text-lg font-bold text-gray-800">Nurse Dashboard</h1>
              <p className="text-xs text-gray-400">MediSense AI · ICU Intelligence Platform</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <UserBadge />

            <button
              onClick={() => setShowMessageModal(true)}
              className="flex items-center gap-1.5 text-xs bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 rounded-lg"
            >
              <MessageSquarePlus size={13} />
              Send Message
            </button>

            <InstructionInbox
              instructions={instructions}
              unreadCount={unreadCount}
              onMarkRead={markRead}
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

        {/* Patient grid — reuses PatientCard as-is */}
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
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {patients.map(p => (
              <PatientCard
                key={p.id}
                patient={p}
                risk={p.current_risk_level ?? 'LOW'}
                probability={(p.current_risk_score ?? 0) / 100}
                onClick={() => navigate('/patient/' + p.id)}
              />
            ))}
          </div>
        )}

        <p className="text-xs text-gray-400 text-center">
          Patient list auto-refreshes every 30 seconds · sorted by risk score DESC
        </p>
      </div>

      {showMessageModal && (
        <SendMessageModal onClose={() => setShowMessageModal(false)} />
      )}
    </div>
  )
}