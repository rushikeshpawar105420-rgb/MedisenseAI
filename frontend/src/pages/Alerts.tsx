import { useNavigate } from 'react-router-dom'
import { ArrowLeft, CheckCircle } from 'lucide-react'
import { usePolling } from '../hooks/usePolling'
import { getOpenAlerts, acknowledgeAlert, resolveAlert } from '../api'
import { useAuth } from '../context/AuthContext'
import UserBadge from '../components/UserBadge'
import type { ICUAlert } from '../types'

export default function Alerts() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const { data, refetch } = usePolling<ICUAlert[]>(getOpenAlerts, 30000)
  const alerts = data ?? []

  const canResolve = user?.role === 'DOCTOR' || user?.role === 'ADMIN'

  const handleAck = async (id: string) => {
    await acknowledgeAlert(id, user?.full_name)
    refetch()
  }

  const handleResolve = async (id: string) => {
    await resolveAlert(id)
    refetch()
  }
  
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between max-w-4xl mx-auto">
          <div className="flex items-center gap-3">
            <button onClick={() => navigate('/')} className="text-gray-400 hover:text-gray-600">
              <ArrowLeft size={20} />
            </button>
            <h1 className="text-lg font-bold text-gray-800">Open Alerts</h1>
            <span className="bg-red-100 text-red-700 text-xs font-semibold px-2 py-0.5 rounded-full">
              {alerts.length}
            </span>
          </div>
          <UserBadge />
        </div>
      </div>
      <div className="max-w-4xl mx-auto px-6 py-6 space-y-3">
        {alerts.length === 0 && (
          <div className="text-center py-16 text-gray-400">
            <CheckCircle size={48} className="mx-auto mb-3 text-green-300" />
            <p className="font-medium">No open alerts</p>
          </div>
        )}
        {alerts.map(alert => (
          <div key={alert.id} className={"bg-white rounded-xl border p-4 flex justify-between items-start " + (alert.severity === 'CRITICAL' ? 'border-red-200' : 'border-orange-200')}>
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className={"text-xs font-bold px-2 py-0.5 rounded-full " + (alert.severity === 'CRITICAL' ? 'bg-red-100 text-red-700' : 'bg-orange-100 text-orange-700')}>
                  {alert.severity}
                </span>
                <span className="text-xs text-gray-400">{new Date(alert.created_at).toLocaleTimeString('en-IN', {hour: '2-digit', minute: '2-digit', hour12: true})}
                </span>
              </div>
              <p className="text-sm text-gray-700">{alert.message}</p>
            </div>
            <div className="flex flex-col gap-2 ml-4">
              <button onClick={() => handleAck(alert.id)} className="text-xs bg-green-50 text-green-700 border border-green-200 px-3 py-1.5 rounded-lg hover:bg-green-100 whitespace-nowrap">
                Acknowledge
              </button>
              {canResolve && (
                <button onClick={() => handleResolve(alert.id)} className="text-xs bg-blue-50 text-blue-700 border border-blue-200 px-3 py-1.5 rounded-lg hover:bg-blue-100 whitespace-nowrap">
                  Resolve
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
