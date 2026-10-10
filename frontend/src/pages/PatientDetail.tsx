import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { usePolling } from '../hooks/usePolling'
import { getPatient, getLatestPrediction, getTimeline } from '../api'
import RiskBadge from '../components/RiskBadge'
import RiskChart from '../components/RiskChart'
import Report24hr from '../components/Report24hr'

export default function PatientDetail() {
  const { id } = useParams() as { id: string }
  const navigate = useNavigate()

  const { data: patient } = usePolling(() => getPatient(id), 30000)
  const { data: prediction } = usePolling(() => getLatestPrediction(id), 30000)
  const { data: timeline } = usePolling(() => getTimeline(id), 30000)

  if (!patient || !prediction) return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <p className="text-gray-400">Loading patient data...</p>
    </div>
  )

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center gap-3 max-w-4xl mx-auto">
          <button onClick={() => navigate('/')} className="text-gray-400 hover:text-gray-600">
            <ArrowLeft size={20} />
          </button>
          <div className="flex-1">
            <h1 className="text-lg font-bold text-gray-800">{patient.name}</h1>
            <p className="text-xs text-gray-400">{patient.patient_code} · {patient.ward} · Bed {patient.bed_number}</p>
          </div>
          <RiskBadge risk={prediction.risk_level} />
        </div>
      </div>
      <div className="max-w-4xl mx-auto px-6 py-6 space-y-4">
        <div className={"rounded-xl border p-5 " + (prediction.risk_level === 'CRITICAL' ? 'bg-red-50 border-red-200' : prediction.risk_level === 'HIGH' ? 'bg-orange-50 border-orange-200' : prediction.risk_level === 'MEDIUM' ? 'bg-yellow-50 border-yellow-200' : 'bg-green-50 border-green-200')}>
          <p className="text-sm text-gray-500 mb-1">Current Sepsis Probability</p>
          <p className={"text-4xl font-bold " + (prediction.risk_level === 'CRITICAL' ? 'text-red-600' : prediction.risk_level === 'HIGH' ? 'text-orange-500' : prediction.risk_level === 'MEDIUM' ? 'text-yellow-600' : 'text-green-600')}>
            {(prediction.sepsis_probability * 100).toFixed(1)}%
          </p>
          <p className="text-xs text-gray-400 mt-1">Last updated: {new Date(prediction.predicted_at).toLocaleTimeString('en-IN', {hour: '2-digit', minute: '2-digit', hour12: true})}
          </p>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-700 mb-3">Patient Information</h2>
          <div className="grid grid-cols-2 gap-3 text-sm">
            {[
              ['Age', patient.age],
              ['Gender', patient.gender],
              ['Diagnosis', patient.diagnosis],
              ['Status', patient.status],
              ['Admitted', new Date(patient.admitted_at).toLocaleDateString('en-IN')],
              ['Model', prediction.model_version],
            ].map(([label, value]) => (
              <div key={label}>
                <p className="text-xs text-gray-400">{label}</p>
                <p className="text-gray-700 font-medium">{value}</p>
              </div>
            ))}
          </div>
        </div>
        {timeline && timeline.length > 0 && (
          <div className="bg-white rounded-xl border border-gray-200 p-5">
            <h2 className="font-semibold text-gray-700 mb-4">Risk Timeline</h2>
            <RiskChart data={timeline} />
          </div>
        )}
        {prediction.top_features && prediction.top_features.length > 0 && (
          <div className="bg-white rounded-xl border border-gray-200 p-5">
            <h2 className="font-semibold text-gray-700 mb-4">Top Contributing Factors</h2>
            <div className="space-y-3">
              {prediction.top_features.map((f: any, i: number) => (
                <div key={i}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-600 font-medium">{f.feature}</span>
                    <span className={"text-xs font-semibold " + (f.direction === 'increases_risk' ? 'text-red-500' : 'text-green-500')}>
                      {f.direction === 'increases_risk' ? 'increases risk' : 'decreases risk'}
                    </span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className={"h-full rounded-full " + (f.direction === 'increases_risk' ? 'bg-red-400' : 'bg-green-400')}
                      style={{ width: Math.min(Math.abs(f.shap_impact) * 300, 100) + '%' }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        <Report24hr patientId={id as string} />
      </div>
    </div>
  )
}
