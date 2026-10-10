import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Activity, Bell } from 'lucide-react'
import { usePolling } from '../hooks/usePolling'
import { getPatients, getLatestPrediction, getOpenAlerts } from '../api'
import PatientCard from '../components/PatientCard'
import UserBadge from '../components/UserBadge'
import type { Patient, Prediction, ICUAlert } from '../types'



export default function Dashboard() {
  const navigate = useNavigate()
  const { data: patients } = usePolling<Patient[]>(getPatients, 30000)
  const { data: alerts } = usePolling<ICUAlert[]>(getOpenAlerts, 30000)
  const [predictions, setPredictions] = useState<Record<string, Prediction>>({})

  useEffect(() => {
    if (!patients) return
    patients.forEach((p: Patient) => {
      getLatestPrediction(p.id)
        .then(pred => setPredictions(prev => ({ ...prev, [p.id]: pred })))
        .catch(() => {})
    })
  }, [patients])

  const openAlerts = alerts?.length ?? 0
  const criticalCount = Object.values(predictions).filter((p) => p.risk_level === 'CRITICAL').length

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center max-w-7xl mx-auto">
          <div className="flex items-center gap-3">
            <Activity className="text-blue-600" size={24} />
            <div>
              <h1 className="text-lg font-bold text-gray-800">MediSense AI</h1>
              <p className="text-xs text-gray-400">ICU Intelligence Platform</p>
            </div>
          </div>
      <div className="flex gap-4 items-center">
  <UserBadge />
  {criticalCount > 0 && (
    <span className="bg-red-100 text-red-700 text-xs font-semibold px-3 py-1 rounded-full animate-pulse">
      {criticalCount} CRITICAL
    </span>
  )}
  <button
    onClick={() => navigate('/doctor/dashboard')}
    className="flex items-center gap-2 bg-blue-600 text-white rounded-lg px-3 py-2 text-sm hover:bg-blue-700"
  >
    Doctor Dashboard
  </button>
  <button
    onClick={() => navigate('/alerts')}
    className="relative flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm hover:bg-gray-50"
  >
    <Bell size={16} />
    Alerts
    {openAlerts > 0 && (
      <span className="absolute -top-1.5 -right-1.5 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
        {openAlerts}
      </span>
    )}
  </button>
</div>
        </div>
      </div>
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="grid grid-cols-4 gap-4 mb-6">
          {[
            { label: 'Total Patients', value: patients?.length ?? 0, color: 'text-blue-600' },
            { label: 'Critical', value: criticalCount, color: 'text-red-600' },
            { label: 'High Risk', value: Object.values(predictions).filter((p) => p.risk_level === 'HIGH').length, color: 'text-orange-500' },
            { label: 'Open Alerts', value: openAlerts, color: 'text-yellow-600' },
          ].map(s => (
            <div key={s.label} className="bg-white rounded-xl border border-gray-200 p-4">
              <p className="text-xs text-gray-400">{s.label}</p>
              <p className={"text-2xl font-bold mt-1 " + s.color}>{s.value}</p>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {patients?.map((p: Patient) => (
            <PatientCard
              key={p.id}
              patient={p}
              risk={predictions[p.id]?.risk_level ?? 'LOW'}
              probability={predictions[p.id]?.sepsis_probability ?? 0}
              onClick={() => navigate('/patient/' + p.id)}
            />
          ))}
        </div>
        <p className="text-xs text-gray-400 text-center mt-6">
          Auto-refreshes every 30 seconds
        </p>
      </div>
    </div>
  )
}
