import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bed, Bell, RefreshCw } from 'lucide-react'
import { downloadPatientDocument, getAllAlerts, getAllPatients, getWardAllocation, releasePatient } from '../../services/adminApi'
import type { AdminAlert, AdminPatient, ReleaseStatus, WardAllocation } from '../../types/admin'

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: 'bg-green-100 text-green-800 border border-green-200',
  DISCHARGED: 'bg-gray-100 text-gray-700 border border-gray-200',
  DECEASED: 'bg-gray-200 text-gray-800 border border-gray-300',
  TRANSFERRED: 'bg-blue-100 text-blue-700 border border-blue-200',
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={'text-xs font-semibold px-2 py-1 rounded-full ' + (STATUS_STYLES[status] ?? STATUS_STYLES.ACTIVE)}>
      {status}
    </span>
  )
}

export default function AdminOverview() {
  const navigate = useNavigate()
  const [patients, setPatients] = useState<AdminPatient[]>([])
  const [wards, setWards] = useState<WardAllocation[]>([])
  const [alerts, setAlerts] = useState<AdminAlert[]>([])
  const [loading, setLoading] = useState(true)
  const [releasingId, setReleasingId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setError(null)
    try {
      const [p, w, a] = await Promise.all([getAllPatients(), getWardAllocation(), getAllAlerts('OPEN')])
      setPatients(p)
      setWards(w)
      setAlerts(a)
    } catch {
      setError('Failed to load admin overview data.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const handleRelease = async (patient: AdminPatient) => {
    const status = window.prompt(
      `Release ${patient.name}. Enter status (DISCHARGED / DECEASED / TRANSFERRED):`,
      'DISCHARGED'
    )
    if (!status) return
    const normalized = status.trim().toUpperCase() as ReleaseStatus
    if (!['DISCHARGED', 'DECEASED', 'TRANSFERRED'].includes(normalized)) {
      window.alert('Invalid status. Must be DISCHARGED, DECEASED, or TRANSFERRED.')
      return
    }
    setReleasingId(patient.id)
    try {
      const released = await releasePatient(patient.id, normalized)
      await refresh()
      if (released.final_report_document_id) {
        window.alert(`${released.name} released. Final report generated — download it from the History table below.`)
      }
    } catch (err: any) {
      window.alert(err?.response?.data?.detail ?? 'Failed to release patient.')
    } finally {
      setReleasingId(null)
    } 
  }

  if (loading) return <p className="text-sm text-gray-400">Loading…</p>

  const activePatients = patients.filter(p => p.status === 'ACTIVE')
  const historyPatients = patients.filter(p => p.status !== 'ACTIVE')

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div className="grid grid-cols-3 gap-4 flex-1">
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <p className="text-xs text-gray-400">Active Patients</p>
            <p className="text-2xl font-bold mt-1 text-blue-600">{activePatients.length}</p>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <p className="text-xs text-gray-400">Wards Occupied</p>
            <p className="text-2xl font-bold mt-1 text-purple-600">{wards.length}</p>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <p className="text-xs text-gray-400">Open Alerts</p>
            <p className="text-2xl font-bold mt-1 text-yellow-600">{alerts.length}</p>
          </div>
        </div>
        <button
          onClick={refresh}
          title="Refresh"
          className="ml-4 flex items-center gap-1 text-xs text-gray-500 border border-gray-200 rounded-lg px-3 py-2 hover:bg-gray-50"
        >
          <RefreshCw size={13} /> Refresh
        </button>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      {/* Ward / bed allocation */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex items-center gap-2 mb-3">
          <Bed className="text-purple-600" size={18} />
          <h3 className="font-semibold text-gray-800 text-sm">Ward / Bed Allocation</h3>
        </div>
        {wards.length === 0 ? (
          <p className="text-xs text-gray-400">No active patients.</p>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {wards.map(w => (
              <div key={w.ward} className="border border-gray-100 rounded-lg p-3">
                <p className="text-sm font-semibold text-gray-800">{w.ward}</p>
                <p className="text-xs text-gray-400 mb-2">{w.beds_occupied} bed(s) occupied</p>
                <ul className="text-xs text-gray-600 space-y-0.5">
                  {w.patients.map(p => (
                    <li key={p.id}>Bed {p.bed_number} · {p.name}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* System-wide alerts */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex items-center gap-2 mb-3">
          <Bell className="text-yellow-600" size={18} />
          <h3 className="font-semibold text-gray-800 text-sm">Open Alerts</h3>
        </div>
        {alerts.length === 0 ? (
          <p className="text-xs text-gray-400">No open alerts.</p>
        ) : (
          <div className="space-y-2">
            {alerts.map(a => (
              <div key={a.id} className="flex justify-between items-center text-xs border-b border-gray-50 pb-2">
                <span>
                  <span className="font-semibold text-gray-800">{a.patient_name}</span> (bed {a.bed_number}) — {a.message}
                </span>
                <span className="text-gray-400">{a.severity}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Active patients — with Release action */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <h3 className="font-semibold text-gray-800 text-sm mb-3">Active Patients</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-gray-400 border-b border-gray-100">
              <th className="pb-2">Patient</th>
              <th className="pb-2">Ward / Bed</th>
              <th className="pb-2">Status</th>
              <th className="pb-2">Admitted</th>
              <th className="pb-2"></th>
            </tr>
          </thead>
          <tbody>
            {activePatients.map(p => (
              <tr key={p.id} className="border-b border-gray-50">
                <td className="py-2">
                  <p className="font-medium text-gray-800">{p.name}</p>
                  <p className="text-xs text-gray-400">{p.patient_code}</p>
                </td>
                <td className="py-2 text-gray-600">{p.ward} / {p.bed_number}</td>
                <td className="py-2"><StatusBadge status={p.status} /></td>
                <td className="py-2 text-xs text-gray-400">{new Date(p.admitted_at).toLocaleString()}</td>
                <td className="py-2 text-right">
                  <button
                    onClick={() => handleRelease(p)}
                    disabled={releasingId === p.id}
                    className="text-xs bg-red-50 text-red-700 border border-red-200 rounded-lg px-3 py-1.5 hover:bg-red-100 disabled:opacity-50"
                  >
                    {releasingId === p.id ? 'Releasing…' : 'Release'}
                  </button>
                </td>
              </tr>
            ))}
            {activePatients.length === 0 && (
              <tr><td colSpan={5} className="py-4 text-center text-xs text-gray-400">No active patients.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {/* History — released patients remain queryable */}
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <h3 className="font-semibold text-gray-800 text-sm mb-3">History (Released Patients)</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-gray-400 border-b border-gray-100">
              <th className="pb-2">Patient</th>
              <th className="pb-2">Ward / Bed</th>
              <th className="pb-2">Status</th>
              <th className="pb-2">Released</th>
              <th className="pb-2"></th>
            </tr>
          </thead>
          <tbody>
            {historyPatients.map(p => (
              <tr key={p.id} className="border-b border-gray-50">
                <td className="py-2">
                  <p className="font-medium text-gray-800">{p.name}</p>
                  <p className="text-xs text-gray-400">{p.patient_code}</p>
                </td>
                <td className="py-2 text-gray-600">{p.ward} / {p.bed_number}</td>
                <td className="py-2"><StatusBadge status={p.status} /></td>
                <td className="py-2 text-xs text-gray-400">
                  {p.released_at ? new Date(p.released_at).toLocaleString() : '—'}
                </td>
                <td className="py-2 text-right space-x-3 whitespace-nowrap">
                  <button
                    onClick={() => navigate(`/patient/${p.id}`)}
                    className="text-xs text-blue-600 hover:text-blue-800 font-medium"
                  >
                    View Record
                  </button>
                  {p.final_report_document_id && (
                    <button
                      onClick={() =>
                        downloadPatientDocument(p.id, p.final_report_document_id!, `final_report_${p.patient_code}.pdf`)
                      }
                      className="text-xs text-green-600 hover:text-green-800 font-medium"
                    >
                      Download Report
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {historyPatients.length === 0 && (
              <tr><td colSpan={5} className="py-4 text-center text-xs text-gray-400">No released patients yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}