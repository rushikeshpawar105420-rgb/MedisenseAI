import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Activity, ChevronDown, ChevronUp } from 'lucide-react'
import { usePolling } from '../hooks/usePolling'
import { getPatient, getLatestPrediction, getTimeline, getPatientJourney } from '../api'
import RiskBadge from '../components/RiskBadge'
import RiskChart from '../components/RiskChart'
import Report24hr from '../components/Report24hr'
import ShapFactorList from '../components/ShapFactorList'

function formatTime(isoString: string | null | undefined): string {
  if (!isoString) return ''
  const s = isoString.endsWith('Z') || isoString.includes('+') ? isoString : isoString + 'Z'
  return new Date(s).toLocaleString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: true
  })
}

function formatDuration(admittedAt: string | null | undefined) {
  if (!admittedAt) return ''
  const diff = Date.now() - new Date(admittedAt).getTime()
  const days  = Math.floor(diff / 86400000)
  const hours = Math.floor((diff % 86400000) / 3600000)
  const mins  = Math.floor((diff % 3600000) / 60000)
  return days + 'd ' + hours + 'h ' + mins + 'm'
}

const eventColors = {
  ADMISSION:    { bg: 'bg-blue-50',   border: 'border-blue-200',   dot: 'bg-blue-500'   },
  DETERIORATION:{ bg: 'bg-red-50',    border: 'border-red-200',    dot: 'bg-red-500'    },
  IMPROVEMENT:  { bg: 'bg-green-50',  border: 'border-green-200',  dot: 'bg-green-500'  },
  ALERT:        { bg: 'bg-orange-50', border: 'border-orange-200', dot: 'bg-orange-500' },
  CURRENT:      { bg: 'bg-purple-50', border: 'border-purple-200', dot: 'bg-purple-500' },
}

function VitalRow({ label, value, unit }: { label: string; value: number | string | null | undefined; unit: string }) {
  if (value == null) return null
  return (
    <div className="flex justify-between py-1.5 border-b border-gray-50">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-xs font-semibold text-gray-700">
        {typeof value === 'number' ? value.toFixed(1) : value} {unit}
      </span>
    </div>
  )
}

export function EventCard({ event }: { event: any }) {
  const [expanded, setExpanded] = useState(false)
  const colors = eventColors[event.type as keyof typeof eventColors] ?? eventColors.CURRENT
  const d      = event.details ?? {}

  return (
    <div className="flex gap-4">
      <div className="flex flex-col items-center">
        <div className={"w-4 h-4 rounded-full flex-shrink-0 mt-1 " + colors.dot} />
        <div className="w-0.5 bg-gray-200 flex-1 mt-1" />
      </div>
      <div className={"flex-1 mb-4 rounded-xl border p-4 " + colors.bg + ' ' + colors.border}>
        <div className="flex justify-between items-start mb-1">
          <span className="font-semibold text-gray-800 text-sm">{event.title}</span>
          <RiskBadge risk={event.risk_level} />
        </div>
        <p className="text-xs text-gray-400 mb-2">{formatTime(event.time)}</p>
        <p className="text-sm text-gray-600">{event.summary}</p>

        {(d.vitals || d.top_features || d.prob_before != null) && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="mt-3 flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800 font-medium"
          >
            {expanded
              ? <><ChevronUp size={14} /> Hide Details</>
              : <><ChevronDown size={14} /> View Details</>
            }
          </button>
        )}

        {expanded && (
          <div className="mt-3 space-y-3 border-t border-gray-200 pt-3">
            {d.prob_before != null && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-2">RISK CHANGE</p>
                <div className="flex gap-6 items-center">
                  <div className="text-center">
                    <p className="text-xs text-gray-400">Before</p>
                    <p className="text-xl font-bold text-orange-500">{(d.prob_before * 100).toFixed(1)}%</p>
                  </div>
                  <span className="text-gray-300 text-lg">to</span>
                  <div className="text-center">
                    <p className="text-xs text-gray-400">After</p>
                    <p className={"text-xl font-bold " + (d.prob_after > d.prob_before ? 'text-red-600' : 'text-green-600')}>
                      {(d.prob_after * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>
              </div>
            )}

            {d.vitals && Object.keys(d.vitals).length > 0 && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-2">VITALS AT EVENT</p>
                <div className="grid grid-cols-2 gap-x-6">
                  <VitalRow label="Heart Rate"     value={d.vitals.heart_rate}        unit="bpm"    />
                  <VitalRow label="Systolic BP"    value={d.vitals.systolic_bp}       unit="mmHg"   />
                  <VitalRow label="Diastolic BP"   value={d.vitals.diastolic_bp}      unit="mmHg"   />
                  <VitalRow label="Temperature"    value={d.vitals.temperature}       unit="C"      />
                  <VitalRow label="SpO2"           value={d.vitals.spo2}              unit="%"      />
                  <VitalRow label="Resp Rate"      value={d.vitals.respiratory_rate}  unit="/min"   />
                  <VitalRow label="MAP"            value={d.vitals.map_value}         unit="mmHg"   />
                  <VitalRow label="WBC"            value={d.vitals.wbc}               unit="k/uL"   />
                  <VitalRow label="Creatinine"     value={d.vitals.creatinine}        unit="mg/dL"  />
                  <VitalRow label="Lactate"        value={d.vitals.lactate}           unit="mmol/L" />
                  <VitalRow label="Glucose"        value={d.vitals.glucose}           unit="mg/dL"  />
                  <VitalRow label="Platelets"      value={d.vitals.platelets}         unit="k/uL"   />
                </div>
              </div>
            )}

            {d.top_features && d.top_features.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-2">SHAP CONTRIBUTORS</p>
                <ShapFactorList features={d.top_features} compact />
              </div>
            )}

            {d.acknowledged_by && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-1">ACKNOWLEDGMENT</p>
                <p className="text-xs text-gray-600">By <strong>{d.acknowledged_by}</strong></p>
                {d.acknowledged_at && <p className="text-xs text-gray-400">{formatTime(d.acknowledged_at)}</p>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default function PatientJourney() {
  const { id } = useParams() as { id: string }
  const navigate = useNavigate()
  const [activeSection, setActiveSection] = useState('overview')

  const { data: patient }    = usePolling(() => getPatient(id), 30000)
  const { data: prediction } = usePolling(() => getLatestPrediction(id), 30000)
  const { data: timeline }   = usePolling(() => getTimeline(id), 30000)
  const { data: journey }    = usePolling(() => getPatientJourney(id), 60000)

  if (!patient || !prediction) return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="text-center">
        <Activity className="mx-auto text-blue-400 mb-3" size={32} />
        <p className="text-gray-400">Loading patient journey...</p>
      </div>
    </div>
  )

  const stats     = journey?.stats ?? {}
  const recs      = journey?.recommendations ?? []
  const narrative = journey?.narrative ?? ''

  const navItems = [
    { id: 'overview',  label: 'Overview'           },
    { id: 'status',    label: 'Current Status'     },
    { id: 'timeline',  label: 'Risk Timeline'      },
    { id: 'report24',  label: '24h Report'         },
    { id: 'shap',      label: 'AI Factors'         },
    { id: 'recs',      label: 'AI Recommendations' },
    { id: 'summary',   label: 'Clinical Summary'   },
  ]

  const scrollTo = (sectionId: string) => {
    setActiveSection(sectionId)
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4 sticky top-0 z-10">
        <div className="flex items-center gap-3 max-w-6xl mx-auto">
          <button onClick={() => navigate('/')} className="text-gray-400 hover:text-gray-600">
            <ArrowLeft size={20} />
          </button>
          <div className="flex-1">
            <h1 className="text-lg font-bold text-gray-800">{patient.name}</h1>
            <p className="text-xs text-gray-400">
              {patient.patient_code} · {patient.ward} · Bed {patient.bed_number}
            </p>
          </div>
          <RiskBadge risk={prediction.risk_level} />
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-4 py-6 flex gap-6">
        <div className="hidden md:block w-48 flex-shrink-0">
          <div className="bg-white rounded-xl border border-gray-200 p-3 sticky top-24">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">Patient Journey</p>
            {navItems.map(item => (
              <button
                key={item.id}
                onClick={() => scrollTo(item.id)}
                className={"w-full text-left text-xs px-3 py-2 rounded-lg mb-1 " +
                  (activeSection === item.id ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-gray-500 hover:bg-gray-50')}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 space-y-5">
          <div id="overview" className="bg-white rounded-xl border border-gray-200 p-5">
            <h2 className="font-semibold text-gray-700 mb-4">Patient Journey Dashboard</h2>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              {[
                { label: 'Patient',        value: patient.name },
                { label: 'Patient ID',     value: patient.patient_code },
                { label: 'Diagnosis',      value: patient.diagnosis },
                { label: 'Admission Time', value: formatTime(patient.admitted_at) },
                { label: 'Current Time',   value: new Date().toLocaleString('en-IN') },
                { label: 'ICU Stay',       value: formatDuration(patient.admitted_at) },
                { label: 'Current Risk',   value: prediction.risk_level },
                { label: 'Total Readings', value: stats.total_readings ?? 0 },
                { label: 'Peak Risk',      value: stats.peak_probability ? (stats.peak_probability * 100).toFixed(1) + '%' : 'N/A' },
              ].map(item => (
                <div key={item.label} className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-400">{item.label}</p>
                  <p className="text-sm font-semibold text-gray-700 mt-0.5">{item.value}</p>
                </div>
              ))}
            </div>
          </div>

          <div id="status" className={"rounded-xl border p-5 " +
            (prediction.risk_level === 'CRITICAL' ? 'bg-red-50 border-red-200' :
             prediction.risk_level === 'HIGH'     ? 'bg-orange-50 border-orange-200' :
             prediction.risk_level === 'MEDIUM'   ? 'bg-yellow-50 border-yellow-200' :
                                                     'bg-green-50 border-green-200')}>
            <h2 className="font-semibold text-gray-700 mb-4">Current Status</h2>
            <div className="flex items-start gap-8">
              <div>
                <p className="text-xs text-gray-500 mb-1">Sepsis Probability</p>
                <p className={"text-5xl font-bold " +
                  (prediction.risk_level === 'CRITICAL' ? 'text-red-600' :
                   prediction.risk_level === 'HIGH'     ? 'text-orange-500' :
                   prediction.risk_level === 'MEDIUM'   ? 'text-yellow-600' : 'text-green-600')}>
                  {(prediction.sepsis_probability * 100).toFixed(1)}%
                </p>
                <p className="text-xs text-gray-400 mt-1">Updated: {formatTime(prediction.predicted_at)}</p>
              </div>
              <div className="flex-1 space-y-2 pt-1">
                {[
                  { label: 'High risk readings', value: (stats.high_risk_count ?? 0) + ' / ' + (stats.total_readings ?? 0) },
                  { label: 'Peak probability',   value: stats.peak_probability ? (stats.peak_probability * 100).toFixed(1) + '%' : 'N/A' },
                  { label: 'Peak recorded at',   value: stats.peak_time ? formatTime(stats.peak_time) : 'N/A' },
                ].map(item => (
                  <div key={item.label} className="flex justify-between text-sm">
                    <span className="text-gray-500">{item.label}</span>
                    <span className="font-semibold text-xs">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {timeline && timeline.length > 0 && (
            <div id="timeline" className="bg-white rounded-xl border border-gray-200 p-5">
              <h2 className="font-semibold text-gray-700 mb-4">Risk Timeline</h2>
              <RiskChart data={timeline} />
            </div>
          )}

          <div id="report24"><Report24hr patientId={id as string} /></div>

          {prediction.top_features && prediction.top_features.length > 0 && (
            <div id="shap" className="bg-white rounded-xl border border-gray-200 p-5">
              <h2 className="font-semibold text-gray-700 mb-4">AI Contributing Factors</h2>
              <ShapFactorList features={prediction.top_features} />
            </div>
          )}

          {recs.length > 0 && (
            <div id="recs" className="bg-blue-50 rounded-xl border border-blue-200 p-5">
              <h2 className="font-semibold text-blue-800 mb-4">AI Recommendations</h2>
              <div className="space-y-2">
                {recs.map((rec: string, i: number) => (
                  <div key={i} className="flex items-start gap-2">
                    <span className="text-blue-400 mt-0.5 text-sm">•</span>
                    <p className="text-sm text-blue-700">{rec}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {narrative && (
            <div id="summary" className="bg-gray-800 rounded-xl p-5">
              <h2 className="font-semibold text-white mb-3">Clinical Summary</h2>
              <p className="text-gray-300 text-sm leading-relaxed">{narrative}</p>
              <p className="text-gray-500 text-xs mt-3">Generated from {stats.total_readings} actual patient readings</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}