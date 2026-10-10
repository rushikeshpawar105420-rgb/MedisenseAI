/**
 * DoctorPatientDetail.tsx
 * ========================
 * Route: /doctor/patient/:patientId
 *
 * Sections (in order):
 *   1. Patient Summary Card  — DoctorSummaryCard
 *   2. Risk Timeline         — reuses existing RiskChart
 *   3. 24-Hour Report        — reuses existing Report24hr
 *   4. AI Contributing Factors — reuses existing ShapFactorList
 *
 * All data is fetched from /api/doctor/* endpoints.
 * Polls every 30 seconds — no manual refresh needed.
 */

import { useState, useEffect, useCallback, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Activity } from 'lucide-react'

import DoctorSummaryCard from '../../components/doctor/DoctorSummaryCard'
import DoctorRiskBadge   from '../../components/doctor/DoctorRiskBadge'
import SendInstructionModal from '../../components/doctor/SendInstructionModal'
import { MessageSquarePlus } from 'lucide-react'

// Reuse existing shared components (no duplication)
import RiskChart      from '../../components/RiskChart'
import Report24hr     from '../../components/Report24hr'
import ShapFactorList from '../../components/ShapFactorList'

import {
  getDoctorPatient,
  getDoctorTimeline,
  getDoctorFactors,
} from '../../services/doctorApi'
import type { DoctorPatientDetail, DoctorTimelinePoint, TopFeature } from '../../types/doctor'

const POLL_MS = 30_000

// ── Simple polling helper (mirrors usePolling but with abort) ─────────────
function usePoll<T>(
  fn: () => Promise<T>,
  interval: number
): { data: T | null; loading: boolean } {
  const [data, setData]       = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const abortRef              = useRef<AbortController | null>(null)

  const fetch = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = new AbortController()
    fn()
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [fn])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, interval)
    return () => { clearInterval(id); abortRef.current?.abort() }
  }, [fetch, interval])

  return { data, loading }
}

// ── Nav section IDs ───────────────────────────────────────────────────────
const NAV_ITEMS = [
  { id: 'summary',   label: 'Patient Summary'   },
  { id: 'timeline',  label: 'Risk Timeline'     },
  { id: 'report24',  label: '24h Report'         },
  { id: 'factors',   label: 'AI Factors'         },
]

// ── Page ──────────────────────────────────────────────────────────────────
export default function DoctorPatientDetail() {
  const { patientId } = useParams<{ patientId: string }>()
  const navigate      = useNavigate()
  const [activeNav, setActiveNav] = useState('summary')
  const [showInstructionModal, setShowInstructionModal] = useState(false)

  // Stable function refs for usePoll
  const fetchPatient  = useCallback(() => getDoctorPatient(patientId!), [patientId])
  const fetchTimeline = useCallback(() => getDoctorTimeline(patientId!), [patientId])
  const fetchFactors  = useCallback(() => getDoctorFactors(patientId!), [patientId])

  const { data: patient,  loading: loadingPatient  } = usePoll<DoctorPatientDetail>(fetchPatient,  POLL_MS)
  const { data: timeline, loading: loadingTimeline } = usePoll<DoctorTimelinePoint[]>(fetchTimeline, POLL_MS)
  const { data: factors }                             = usePoll<any>(fetchFactors, POLL_MS)

  const scrollTo = (id: string) => {
    setActiveNav(id)
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })
  }

  if (loadingPatient) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <Activity className="mx-auto text-blue-400 mb-3 animate-pulse" size={32} />
          <p className="text-gray-400">Loading patient data…</p>
        </div>
      </div>
    )
  }

  if (!patient) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-red-500">Patient not found.</p>
      </div>
    )
  }

  const shapFeatures: TopFeature[] = factors?.top_features ?? []

  return (
    <div className="min-h-screen bg-gray-50">

      {/* ── Sticky header ── */}
      <div className="bg-white border-b border-gray-200 px-6 py-4 sticky top-0 z-10">
        <div className="flex items-center gap-3 max-w-6xl mx-auto">
          <button
            onClick={() => navigate('/doctor/dashboard')}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <ArrowLeft size={20} />
          </button>
          <div className="flex-1">
            <h1 className="text-lg font-bold text-gray-800">{patient.name}</h1>
            <p className="text-xs text-gray-400">
              {patient.patient_code} · {patient.ward} · Bed {patient.bed_number}
            </p>
          </div>
          <DoctorRiskBadge risk={patient.current_risk_level} size="md" />
        </div>
      </div>

      {/* ── Layout: sidebar nav + main content ── */}
      <div className="max-w-6xl mx-auto px-4 py-6 flex gap-6">

        {/* Side nav */}
        <div className="hidden md:block w-48 flex-shrink-0">
          <div className="bg-white rounded-xl border border-gray-200 p-3 sticky top-24">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">
              Sections
            </p>
            {NAV_ITEMS.map(item => (
              <button
                key={item.id}
                onClick={() => scrollTo(item.id)}
                className={`w-full text-left text-xs px-3 py-2 rounded-lg mb-1 transition-colors ${
                  activeNav === item.id
                    ? 'bg-blue-50 text-blue-700 font-semibold'
                    : 'text-gray-500 hover:bg-gray-50'
                }`}
              >
                {item.label}
              </button>
            ))}
            <div className="border-t border-gray-100 mt-3 pt-3">
              <p className="text-xs text-gray-300 text-center">
                Auto-refresh 30s
              </p>
            </div>
          </div>
        </div>

        {/* Main sections */}
        <div className="flex-1 space-y-5">

          {/* 1. Patient Summary */}
          <div id="summary">
            <div className="flex justify-end mb-2">
              <button
                onClick={() => setShowInstructionModal(true)}
                className="flex items-center gap-1.5 text-xs bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 rounded-lg"
              >
                <MessageSquarePlus size={13} />
                Send Instruction
              </button>
            </div>
            <DoctorSummaryCard patient={patient} />
            {showInstructionModal && (
              <SendInstructionModal
                patientId={patientId!}
                patientName={patient.name}
                onClose={() => setShowInstructionModal(false)}
              />
            )}
          </div>

          {/* 2. Risk Timeline */}
          <div id="timeline" className="bg-white rounded-xl border border-gray-200 p-5">
            <h2 className="font-semibold text-gray-700 mb-4">Risk Timeline</h2>
            {loadingTimeline ? (
              <p className="text-sm text-gray-400">Loading timeline…</p>
            ) : timeline && timeline.length > 0 ? (
              <RiskChart data={timeline} />
            ) : (
              <p className="text-sm text-gray-400">No timeline data available.</p>
            )}
          </div>

          {/* 3. 24-Hour Report — reuse existing component directly */}
          <div id="report24">
            {/* Report24hr fetches its own data internally via get24hrReport */}
            {/* We point it at the doctor endpoint by overriding the internal
                fetch — but since the doctor /report route proxies the same
                data, we can safely use the existing component with the same
                patientId. The component calls /api/predictions/24hr-report
                which returns identical data. No duplication. */}
            <Report24hr patientId={patientId!} />
          </div>

          {/* 4. AI Contributing Factors */}
          <div id="factors" className="bg-white rounded-xl border border-gray-200 p-5">
            <h2 className="font-semibold text-gray-700 mb-1">AI Contributing Factors</h2>
            <p className="text-xs text-gray-400 mb-4">
              SHAP values sorted by impact magnitude — positive values increase risk,
              negative values decrease risk.
            </p>
            {shapFeatures.length > 0 ? (
              <ShapFactorList features={shapFeatures} />
            ) : (
              <p className="text-sm text-gray-400">No SHAP data available for latest prediction.</p>
            )}
          </div>

        </div>
      </div>
    </div>
  )
}