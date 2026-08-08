/**
 * DoctorSummaryCard.tsx
 * =====================
 * Top-of-page patient summary card used in DoctorPatientDetail.
 * Mirrors the "Current Status" section in PatientJourney.tsx but is
 * extracted so it is reusable across Doctor pages.
 */

import { Calendar, User, Bed, Clock } from 'lucide-react'
import DoctorRiskBadge from './DoctorRiskBadge'
import type { DoctorPatientDetail } from '../../types/doctor'

interface Props {
  patient: DoctorPatientDetail
}

function formatDate(iso: string | null | undefined) {
  if (!iso) return '—'
  const s = iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z'
  return new Date(s).toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  })
}

function riskColor(level: string | null | undefined) {
  if (level === 'CRITICAL') return 'text-red-600'
  if (level === 'HIGH')     return 'text-orange-500'
  if (level === 'MEDIUM')   return 'text-yellow-600'
  return 'text-green-600'
}

function riskBg(level: string | null | undefined) {
  if (level === 'CRITICAL') return 'bg-red-50 border-red-200'
  if (level === 'HIGH')     return 'bg-orange-50 border-orange-200'
  if (level === 'MEDIUM')   return 'bg-yellow-50 border-yellow-200'
  return 'bg-green-50 border-green-200'
}

export default function DoctorSummaryCard({ patient }: Props) {
  return (
    <div className={`rounded-xl border p-5 ${riskBg(patient.current_risk_level)}`}>
      {/* Header row */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <h2 className="text-xl font-bold text-gray-800">{patient.name}</h2>
          <p className="text-sm text-gray-500 mt-0.5">{patient.patient_code}</p>
        </div>
        <DoctorRiskBadge risk={patient.current_risk_level} size="md" />
      </div>

      {/* Info grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
        <InfoCell icon={<User size={14} />}     label="Age / Gender"
          value={`${patient.age} yr · ${patient.gender}`} />
        <InfoCell icon={<Bed size={14} />}      label="Bed Number"
          value={patient.bed_number} />
        <InfoCell icon={<Calendar size={14} />} label="Admitted"
          value={formatDate(patient.admitted_at)} />
        <InfoCell icon={<Clock size={14} />}    label="Last Updated"
          value={formatDate(patient.last_updated)} />
      </div>

      {/* Risk metrics */}
      <div className="grid grid-cols-3 gap-4 border-t border-gray-200 pt-4">
        <RiskMetric
          label="Current Risk"
          value={patient.current_risk_score != null
            ? `${patient.current_risk_score.toFixed(1)}%`
            : 'N/A'}
          color={riskColor(patient.current_risk_level)}
        />
        <RiskMetric
          label="Avg Risk (24h)"
          value={patient.avg_risk_24h != null
            ? `${patient.avg_risk_24h.toFixed(1)}%`
            : 'N/A'}
          color="text-gray-700"
        />
        <RiskMetric
          label="Risk Category"
          value={patient.current_risk_level ?? 'N/A'}
          color={riskColor(patient.current_risk_level)}
        />
      </div>
    </div>
  )
}

function InfoCell({
  icon, label, value
}: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="bg-white/70 rounded-lg px-3 py-2">
      <div className="flex items-center gap-1.5 text-gray-400 mb-0.5">
        {icon}
        <span className="text-xs">{label}</span>
      </div>
      <p className="text-sm font-semibold text-gray-700">{value}</p>
    </div>
  )
}

function RiskMetric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div className="text-center">
      <p className="text-xs text-gray-400 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  )
}