/**
 * DoctorPatientTable.tsx
 * ======================
 * Sortable, colour-coded patient table for the Doctor Dashboard main page.
 * Receives pre-sorted data (sorted DESC by risk on the backend) and renders it.
 * Supports pagination for 100+ patients.
 */

import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Eye } from 'lucide-react'
import DoctorRiskBadge from './DoctorRiskBadge'
import type { DoctorPatientListItem } from '../../types/doctor'

interface Props {
  patients: DoctorPatientListItem[]
}

const PAGE_SIZE = 20

function formatTime(iso: string | null | undefined) {
  if (!iso) return '—'
  const s = iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z'
  return new Date(s).toLocaleString('en-IN', {
    day: '2-digit', month: 'short',
    hour: '2-digit', minute: '2-digit', hour12: true,
  })
}

function rowBg(level: string | null | undefined) {
  if (level === 'CRITICAL') return 'bg-red-50 border-l-4 border-l-red-500'
  if (level === 'HIGH')     return 'bg-orange-50 border-l-4 border-l-orange-400'
  if (level === 'MEDIUM')   return 'bg-yellow-50 border-l-4 border-l-yellow-400'
  return 'border-l-4 border-l-green-400'
}

export default function DoctorPatientTable({ patients }: Props) {
  const navigate  = useNavigate()
  const [page, setPage] = useState(1)

  const totalPages = Math.max(1, Math.ceil(patients.length / PAGE_SIZE))
  const pageRows = useMemo(() => {
    const start = (page - 1) * PAGE_SIZE
    return patients.slice(start, start + PAGE_SIZE)
  }, [patients, page])

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              {['Sr No', 'Bed No', 'Patient Name', 'Current Risk', 'Avg Risk (24h)',
                'Risk Level', 'Last Updated', 'Action'].map(h => (
                <th
                  key={h}
                  className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wide"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pageRows.map((p, idx) => {
              const srNo = (page - 1) * PAGE_SIZE + idx + 1
              return (
                <tr
                  key={p.id}
                  className={`${rowBg(p.current_risk_level)} hover:brightness-95 transition-all cursor-pointer`}
                  onClick={() => navigate(`/doctor/patient/${p.id}`)}
                >
                  {/* Sr No */}
                  <td className="py-3 px-4 text-gray-400 text-xs">{srNo}</td>

                  {/* Bed Number */}
                  <td className="py-3 px-4 font-semibold text-gray-700">
                    {p.bed_number}
                  </td>

                  {/* Patient Name */}
                  <td className="py-3 px-4">
                    <div>
                      <p className="font-semibold text-gray-800">{p.name}</p>
                      <p className="text-xs text-gray-400">
                        {p.age}y · {p.gender} · {p.ward}
                      </p>
                    </div>
                  </td>

                  {/* Current Risk Score */}
                  <td className="py-3 px-4">
                    {p.current_risk_score != null ? (
                      <span
                        className={`text-base font-bold ${
                          p.current_risk_level === 'CRITICAL' ? 'text-red-600' :
                          p.current_risk_level === 'HIGH'     ? 'text-orange-500' :
                          p.current_risk_level === 'MEDIUM'   ? 'text-yellow-600' :
                                                                  'text-green-600'
                        }`}
                      >
                        {p.current_risk_score.toFixed(1)}%
                      </span>
                    ) : (
                      <span className="text-gray-300 text-xs">N/A</span>
                    )}
                  </td>

                  {/* Avg Risk 24h */}
                  <td className="py-3 px-4 text-gray-600">
                    {p.avg_risk_24h != null
                      ? `${p.avg_risk_24h.toFixed(1)}%`
                      : <span className="text-gray-300 text-xs">—</span>}
                  </td>

                  {/* Risk Level Badge */}
                  <td className="py-3 px-4">
                    <DoctorRiskBadge risk={p.current_risk_level} />
                  </td>

                  {/* Last Updated */}
                  <td className="py-3 px-4 text-xs text-gray-500">
                    {formatTime(p.last_updated)}
                  </td>

                  {/* View Details */}
                  <td className="py-3 px-4" onClick={e => e.stopPropagation()}>
                    <button
                      onClick={() => navigate(`/doctor/patient/${p.id}`)}
                      className="flex items-center gap-1.5 text-xs font-medium text-blue-600 hover:text-blue-800 bg-blue-50 hover:bg-blue-100 px-3 py-1.5 rounded-lg transition-colors"
                    >
                      <Eye size={12} />
                      View Details
                    </button>
                  </td>
                </tr>
              )
            })}

            {patients.length === 0 && (
              <tr>
                <td colSpan={8} className="text-center py-12 text-gray-400">
                  No patients found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-3 border-t border-gray-100">
          <p className="text-xs text-gray-400">
            Showing {(page - 1) * PAGE_SIZE + 1}–
            {Math.min(page * PAGE_SIZE, patients.length)} of {patients.length} patients
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="p-1.5 rounded-lg border border-gray-200 disabled:opacity-40 hover:bg-gray-50"
            >
              <ChevronLeft size={14} />
            </button>
            <span className="text-xs text-gray-500 flex items-center px-2">
              {page} / {totalPages}
            </span>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="p-1.5 rounded-lg border border-gray-200 disabled:opacity-40 hover:bg-gray-50"
            >
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}