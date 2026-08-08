import { useEffect, useState } from 'react'
import { get24hrReport, getPatientJourney } from '../api'
import {
  TrendingUp, TrendingDown, Minus, AlertTriangle, Activity,
  ChevronDown, ChevronUp, Clock, MapPin, Heart, Thermometer,
  Wind, Droplets
} from 'lucide-react'
import RiskBadge from './RiskBadge'
import ShapFactorList from './ShapFactorList'
import type { TopFeature } from '../types'

// ── Types ──────────────────────────────────────────────────────────────────

interface ReportWindow {
  label: string
  count: number
  avg_risk: number | null
  min_risk: number | null
  max_risk: number | null
  alert_count: number
  trend: 'Rising' | 'Falling' | 'Stable'
  has_data: boolean
  // enriched fields from backend
  peak_time: string | null
  peak_risk: number | null
  readings: { time: string; time_iso: string; probability: number; risk_level: string }[]
  latest_vitals: Record<string, number | null> | null
  abnormal_flags: string[]
  risk_zone: 'CRITICAL' | 'HIGH' | 'MODERATE' | 'LOW' | null
  clinical_action: string | null
  top_features: TopFeature[] | null
}

interface Report {
  windows: ReportWindow[]
  interpretation: string[]
  latest_timestamp: string | null
  current_risk_pct: number
  current_risk_level: string
}

// ── Helpers ────────────────────────────────────────────────────────────────

function TrendIcon({ trend }: { trend: string }) {
  if (trend === 'Rising')  return <TrendingUp  size={14} className="inline text-red-500 mr-1" />
  if (trend === 'Falling') return <TrendingDown size={14} className="inline text-green-500 mr-1" />
  return <Minus size={14} className="inline text-gray-400 mr-1" />
}

function trendColor(trend: string) {
  if (trend === 'Rising')  return 'text-red-600 font-semibold'
  if (trend === 'Falling') return 'text-green-600 font-semibold'
  return 'text-gray-500'
}

function riskColor(pct: number | null) {
  if (pct == null) return 'text-gray-300'
  if (pct >= 80) return 'text-red-600 font-bold'
  if (pct >= 60) return 'text-orange-500 font-semibold'
  if (pct >= 40) return 'text-yellow-600 font-semibold'
  return 'text-green-600'
}

function zoneBadge(zone: string | null) {
  if (!zone) return null
  const map: Record<string, string> = {
    CRITICAL: 'bg-red-100 text-red-700 border border-red-200',
    HIGH:     'bg-orange-100 text-orange-700 border border-orange-200',
    MODERATE: 'bg-yellow-100 text-yellow-700 border border-yellow-200',
    LOW:      'bg-green-100 text-green-700 border border-green-200',
  }
  return map[zone] ?? 'bg-gray-100 text-gray-600'
}

function actionBorder(zone: string | null) {
  const map: Record<string, string> = {
    CRITICAL: 'border-red-400 bg-red-50',
    HIGH:     'border-orange-400 bg-orange-50',
    MODERATE: 'border-yellow-400 bg-yellow-50',
    LOW:      'border-green-400 bg-green-50',
  }
  return zone ? (map[zone] ?? 'border-gray-300 bg-gray-50') : 'border-gray-300 bg-gray-50'
}

// Vital sign display config: field → { label, unit, normalNote }
const VITAL_CONFIG: Record<string, { label: string; unit: string; normal: string }> = {
  heart_rate:       { label: 'Heart Rate',      unit: 'bpm',     normal: '60–100' },
  systolic_bp:      { label: 'Systolic BP',     unit: 'mmHg',    normal: '≥100' },
  diastolic_bp:     { label: 'Diastolic BP',    unit: 'mmHg',    normal: '60–90' },
  temperature:      { label: 'Temperature',     unit: '°C',      normal: '36.5–37.5' },
  spo2:             { label: 'SpO₂',            unit: '%',       normal: '≥94' },
  respiratory_rate: { label: 'Resp Rate',       unit: '/min',    normal: '≤22' },
  map_value:        { label: 'MAP',             unit: 'mmHg',    normal: '≥65' },
  lactate:          { label: 'Serum Lactate',   unit: 'mmol/L',  normal: '<2.0' },
  creatinine:       { label: 'Creatinine',      unit: 'mg/dL',   normal: '<1.2' },
  wbc:              { label: 'WBC',             unit: 'k/μL',    normal: '4–11' },
  glucose:          { label: 'Glucose',         unit: 'mg/dL',   normal: '70–140' },
  platelets:        { label: 'Platelets',       unit: 'k/μL',    normal: '150–400' },
}

function isAbnormal(key: string, val: number): boolean {
  const checks: Record<string, (v: number) => boolean> = {
    heart_rate:       v => v > 100 || v < 60,
    systolic_bp:      v => v < 100,
    spo2:             v => v < 94,
    temperature:      v => v > 38.3 || v < 36.0,
    respiratory_rate: v => v > 22,
    map_value:        v => v < 65,
    lactate:          v => v > 2.0,
    creatinine:       v => v > 1.2,
    wbc:              v => v > 12 || v < 4,
  }
  return checks[key] ? checks[key](val) : false
}

// ── Journey helpers ────────────────────────────────────────────────────────

function formatTime(iso: string) {
  const s = iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z'
  return new Date(s).toLocaleString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: true,
  })
}

const eventColors = {
  ADMISSION:    { bg: 'bg-blue-50',   border: 'border-blue-200',   dot: 'bg-blue-500' },
  DETERIORATION:{ bg: 'bg-red-50',    border: 'border-red-200',    dot: 'bg-red-500' },
  IMPROVEMENT:  { bg: 'bg-green-50',  border: 'border-green-200',  dot: 'bg-green-500' },
  ALERT:        { bg: 'bg-orange-50', border: 'border-orange-200', dot: 'bg-orange-500' },
  CURRENT:      { bg: 'bg-purple-50', border: 'border-purple-200', dot: 'bg-purple-500' },
}

function VitalRow({ label, value, unit }: { label: string; value: any; unit: string }) {
  if (value == null) return null
  return (
    <div className="flex justify-between py-1 border-b border-gray-50">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-xs font-semibold text-gray-700">
        {typeof value === 'number' ? value.toFixed(1) : value} {unit}
      </span>
    </div>
  )
}

function JourneyEventCard({ event }: { event: any }) {
  const [open, setOpen] = useState(false)
  const c = eventColors[event.type as keyof typeof eventColors] ?? eventColors.CURRENT
  const d = event.details ?? {}
  return (
    <div className="flex gap-4">
      <div className="flex flex-col items-center">
        <div className={`w-4 h-4 rounded-full flex-shrink-0 mt-1 ${c.dot}`} />
        <div className="w-0.5 bg-gray-200 flex-1 mt-1" />
      </div>
      <div className={`flex-1 mb-4 rounded-xl border p-4 ${c.bg} ${c.border}`}>
        <div className="flex justify-between items-start mb-1">
          <span className="font-semibold text-gray-800 text-sm">{event.title}</span>
          <RiskBadge risk={event.risk_level} />
        </div>
        <p className="text-xs text-gray-400 mb-2">{formatTime(event.time)}</p>
        <p className="text-sm text-gray-600">{event.summary}</p>
        {(d.vitals || d.top_features || d.prob_before != null) && (
          <button onClick={() => setOpen(!open)}
            className="mt-3 flex items-center gap-1 text-xs text-blue-600 font-medium">
            {open ? <><ChevronUp size={13} /> Hide Details</> : <><ChevronDown size={13} /> View Details</>}
          </button>
        )}
        {open && (
          <div className="mt-3 space-y-3 border-t border-gray-200 pt-3">
            {d.prob_before != null && (
              <div>
                <p className="text-xs font-semibold text-gray-400 mb-2">RISK CHANGE</p>
                <div className="flex gap-4 items-center">
                  <div className="text-center">
                    <p className="text-xs text-gray-400">Before</p>
                    <p className="text-xl font-bold text-orange-500">{(d.prob_before * 100).toFixed(1)}%</p>
                  </div>
                  <span className="text-gray-300">→</span>
                  <div className="text-center">
                    <p className="text-xs text-gray-400">After</p>
                    <p className={`text-xl font-bold ${d.prob_after > d.prob_before ? 'text-red-600' : 'text-green-600'}`}>
                      {(d.prob_after * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>
              </div>
            )}
            {d.vitals && Object.keys(d.vitals).length > 0 && (
              <div>
                <p className="text-xs font-semibold text-gray-400 mb-2">VITALS AT EVENT</p>
                <div className="grid grid-cols-2 gap-x-4">
                  {Object.entries(VITAL_CONFIG).map(([key, cfg]) =>
                    d.vitals[key] != null
                      ? <VitalRow key={key} label={cfg.label} value={d.vitals[key]} unit={cfg.unit} />
                      : null
                  )}
                </div>
              </div>
            )}
            {d.top_features && d.top_features.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-gray-400 mb-2">SHAP CONTRIBUTORS</p>
                <ShapFactorList features={d.top_features} compact />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

// ── Window Detail Panel ────────────────────────────────────────────────────

function WindowDetailPanel({ row }: { row: ReportWindow }) {
  return (
    <tr className="bg-slate-50/70">
      <td colSpan={8} className="px-4 py-4">
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">

          {/* ── Top bar: risk zone + peak ── */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 bg-gray-50/60">
            <div className="flex items-center gap-2">
              {row.risk_zone && (
                <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${zoneBadge(row.risk_zone)}`}>
                  {row.risk_zone}
                </span>
              )}
              <span className="text-xs text-gray-500">{row.label} — {row.count} readings</span>
            </div>
            {row.peak_time && row.peak_risk != null && (
              <span className="text-xs text-gray-400">
                Peak: <span className={`font-semibold ${riskColor(row.peak_risk)}`}>{row.peak_risk}%</span>
                {' '}at {row.peak_time}
              </span>
            )}
          </div>

          <div className="p-4 space-y-4">

            {/* ── Risk trajectory ── */}
            {row.readings && row.readings.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                  Risk Trajectory — each reading
                </p>
                <div className="flex flex-wrap gap-2">
                  {row.readings.map((r, i) => (
                    <div key={i} className="flex flex-col items-center">
                      <div className={`
                        text-xs font-bold px-2 py-1 rounded-lg min-w-[48px] text-center
                        ${r.probability >= 80 ? 'bg-red-100 text-red-700' :
                          r.probability >= 60 ? 'bg-orange-100 text-orange-700' :
                          r.probability >= 40 ? 'bg-yellow-100 text-yellow-700' :
                                                'bg-green-100 text-green-700'}
                      `}>
                        {r.probability}%
                      </div>
                      <span className="text-xs text-gray-400 mt-1">{r.time}</span>
                    </div>
                  ))}
                </div>
                {/* Mini trend bar */}
                {row.readings.length > 1 && (
                  <div className="mt-2 flex items-end gap-0.5 h-8">
                    {row.readings.map((r, i) => (
                      <div
                        key={i}
                        title={`${r.time}: ${r.probability}%`}
                        className={`flex-1 rounded-sm transition-all ${
                          r.probability >= 80 ? 'bg-red-400' :
                          r.probability >= 60 ? 'bg-orange-400' :
                          r.probability >= 40 ? 'bg-yellow-400' : 'bg-green-400'
                        }`}
                        style={{ height: `${Math.max(r.probability, 5)}%` }}
                      />
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

              {/* ── Latest vitals in this window ── */}
              {row.latest_vitals && Object.values(row.latest_vitals).some(v => v != null) && (
                <div>
                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                    Vitals snapshot (window end)
                  </p>
                  <div className="space-y-0.5">
                    {Object.entries(VITAL_CONFIG).map(([key, cfg]) => {
                      const val = row.latest_vitals![key]
                      if (val == null) return null
                      const bad = isAbnormal(key, val)
                      return (
                        <div key={key} className={`flex justify-between items-center py-1.5 px-2 rounded ${bad ? 'bg-red-50' : 'bg-gray-50'}`}>
                          <span className="text-xs text-gray-500">{cfg.label}</span>
                          <div className="flex items-center gap-1.5">
                            <span className={`text-xs font-semibold ${bad ? 'text-red-600' : 'text-gray-700'}`}>
                              {typeof val === 'number' ? val.toFixed(1) : val} {cfg.unit}
                            </span>
                            {bad && <AlertTriangle size={10} className="text-red-400" />}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              <div className="space-y-4">
                {/* ── Abnormal flags ── */}
                {row.abnormal_flags && row.abnormal_flags.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                      Abnormal values
                    </p>
                    <div className="space-y-1.5">
                      {row.abnormal_flags.map((flag, i) => (
                        <div key={i} className="flex items-start gap-2 bg-red-50 rounded-lg px-2.5 py-1.5">
                          <AlertTriangle size={11} className="text-red-400 mt-0.5 flex-shrink-0" />
                          <span className="text-xs text-red-700">{flag}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* ── SHAP features at peak ── */}
                {row.top_features && row.top_features.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                      Top risk factors (at window peak)
                    </p>
                    <ShapFactorList features={row.top_features.slice(0, 5)} compact />
                  </div>
                )}
              </div>
            </div>

            {/* ── Clinical action — full width, always shown ── */}
            {row.clinical_action && (
              <div className={`rounded-lg p-3 border-l-4 ${actionBorder(row.risk_zone)}`}>
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">
                  Recommended Clinical Action
                </p>
                <p className="text-sm text-gray-700 leading-relaxed">{row.clinical_action}</p>
              </div>
            )}

          </div>
        </div>
      </td>
    </tr>
  )
}

// ── Main Component ─────────────────────────────────────────────────────────

export default function Report24hr({ patientId }: { patientId: string }) {
  const [report, setReport]           = useState<Report | null>(null)
  const [expandedRow, setExpandedRow] = useState<number | null>(null)
  const [journeyOpen, setJourneyOpen] = useState(false)
  const [journeyData, setJourneyData] = useState<any>(null)
  const [journeyLoading, setJourneyLoading] = useState(false)

  useEffect(() => {
    get24hrReport(patientId).then(setReport).catch(() => {})
  }, [patientId])

  const toggleRow = (i: number) => setExpandedRow(prev => prev === i ? null : i)

  const toggleJourney = async () => {
    if (!journeyOpen && !journeyData) {
      setJourneyLoading(true)
      try {
        const data = await getPatientJourney(patientId)
        setJourneyData(data)
      } catch { } finally {
        setJourneyLoading(false)
      }
    }
    setJourneyOpen(prev => !prev)
  }

  if (!report || !report.windows || report.windows.length === 0) return null
  if (!report.windows.some(w => w.has_data)) return null

  const events: any[] = journeyData?.events ?? []

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 space-y-5">

      {/* ── Header ── */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity size={16} className="text-gray-400" />
          <h2 className="font-semibold text-gray-700">24-Hour Clinical Summary</h2>
        </div>
        {report.latest_timestamp && (
          <div className="text-right">
            <p className="text-xs text-gray-400">Latest reading</p>
            <p className="text-xs font-semibold text-gray-600">{report.latest_timestamp}</p>
          </div>
        )}
      </div>

      {/* ── Table ── */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-100">
              <th className="text-left   py-2 px-3 text-xs text-gray-400 font-medium">Window</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Readings</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Avg Sepsis Risk</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Min</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Max</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Alerts</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Trend</th>
              <th className="text-center py-2 px-3 text-xs text-gray-400 font-medium">Details</th>
            </tr>
          </thead>
          <tbody>
            {report.windows.map((row, i) => (
              <>
                <tr
                  key={`row-${i}`}
                  className={
                    'border-b border-gray-50 hover:bg-gray-50 transition-colors ' +
                    (i === 0 ? 'bg-blue-50/40' : '') +
                    (expandedRow === i ? ' border-b-0' : '')
                  }
                >
                  <td className={'py-3 px-3 font-medium ' + (i === 0 ? 'text-blue-700' : 'text-gray-700')}>
                    {i === 0 && <span className="inline-block w-1.5 h-1.5 rounded-full bg-blue-500 mr-2 animate-pulse" />}
                    {row.label}
                  </td>
                  <td className="py-3 px-3 text-center text-gray-500">
                    {row.has_data ? row.count : <span className="text-gray-200">—</span>}
                  </td>
                  <td className={'py-3 px-3 text-center ' + riskColor(row.avg_risk)}>
                    {row.avg_risk != null ? row.avg_risk.toFixed(1) + '%' : <span className="text-gray-200">—</span>}
                  </td>
                  <td className="py-3 px-3 text-center text-green-600">
                    {row.min_risk != null ? row.min_risk.toFixed(1) + '%' : <span className="text-gray-200">—</span>}
                  </td>
                  <td className="py-3 px-3 text-center text-red-500">
                    {row.max_risk != null ? row.max_risk.toFixed(1) + '%' : <span className="text-gray-200">—</span>}
                  </td>
                  <td className="py-3 px-3 text-center">
                    {row.alert_count > 0
                      ? <span className="inline-flex items-center gap-1 text-xs font-bold text-red-500"><AlertTriangle size={11} />{row.alert_count}</span>
                      : <span className="text-gray-200 text-xs">0</span>}
                  </td>
                  <td className={'py-3 px-3 text-center text-xs ' + trendColor(row.trend)}>
                    {row.has_data
                      ? <><TrendIcon trend={row.trend} />{row.trend}</>
                      : <span className="text-gray-200">—</span>}
                  </td>
                  <td className="py-3 px-3 text-center">
                    {row.has_data && (
                      <button
                        onClick={() => toggleRow(i)}
                        className={
                          'inline-flex items-center gap-1 text-xs font-medium px-2.5 py-1 rounded-full border transition-colors ' +
                          (expandedRow === i
                            ? 'bg-blue-600 text-white border-blue-600'
                            : 'text-blue-600 border-blue-200 hover:bg-blue-50')
                        }
                      >
                        {expandedRow === i ? <><ChevronUp size={11} /> Hide</> : <><ChevronDown size={11} /> View Details</>}
                      </button>
                    )}
                  </td>
                </tr>

                {expandedRow === i && (
                  <WindowDetailPanel key={`detail-${i}`} row={row} />
                )}
              </>
            ))}
          </tbody>
        </table>
      </div>

      {/* ── Clinical Interpretation ── */}
      {report.interpretation && report.interpretation.length > 0 && (
        <div className="border-t border-gray-100 pt-4">
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
            Clinical Interpretation
          </p>
          <ul className="space-y-1.5">
            {report.interpretation.map((line, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-gray-300 flex-shrink-0" />
                {line}
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-xs text-gray-300 text-right">
        All windows calculated from latest prediction timestamp
      </p>

      {/* ── View Patient Journey ── */}
      <div className="border-t border-gray-100 pt-4">
        <button
          onClick={toggleJourney}
          className={
            'w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl border text-sm font-medium transition-colors ' +
            (journeyOpen
              ? 'bg-gray-800 text-white border-gray-800 hover:bg-gray-700'
              : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50')
          }
        >
          <Clock size={14} />
          {journeyLoading ? 'Loading Patient Journey...'
            : journeyOpen ? 'Hide Patient Journey ↑'
            : 'View Patient Journey ↓'}
        </button>

        {journeyOpen && !journeyLoading && (
          <div className="mt-5">
            <div className="flex items-center gap-2 mb-4">
              <MapPin size={14} className="text-gray-400" />
              <h3 className="font-semibold text-gray-700 text-sm">
                Patient Journey — {events.length} Events
              </h3>
            </div>
            {events.length === 0
              ? <p className="text-sm text-gray-400 text-center py-4">No journey events recorded yet.</p>
              : events.map((ev, i) => <JourneyEventCard key={i} event={ev} />)
            }
          </div>
        )}
      </div>

    </div>
  )
}