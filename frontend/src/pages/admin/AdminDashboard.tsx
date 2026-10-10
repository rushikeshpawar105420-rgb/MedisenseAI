/**
 * AdminDashboard.tsx
 * ==================
 * Phase 3 — dedicated Admin control surface, separate from the shared
 * Admin/Nurse "/" dashboard (pages/Dashboard.tsx, untouched).
 *
 * Tabs:
 *   - Overview            : central visibility (patients incl. history,
 *                            ward/bed allocation, system-wide alerts) +
 *                            Release Patient action.
 *   - Admit Patient        : Admit Patient form.
 *   - Staff & Assignments  : doctor/nurse account creation + assignment
 *                            management (doctor↔patient, nurse↔ward).
 */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Activity, LayoutGrid, ShieldCheck, UserPlus, Users } from 'lucide-react'
import UserBadge from '../../components/UserBadge'
import AdminOverview from '../../components/admin/AdminOverview'
import AdmitPatientForm from '../../components/admin/AdmitPatientForm'
import StaffAssignmentPanel from '../../components/admin/StaffAssignmentPanel'
import { useDashboardEvents } from '../../hooks/useDashboardEvents'

type Tab = 'overview' | 'admit' | 'staff'

const TABS: { id: Tab; label: string; icon: typeof LayoutGrid }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutGrid },
  { id: 'admit', label: 'Admit Patient', icon: UserPlus },
  { id: 'staff', label: 'Staff & Assignments', icon: Users },
]

export default function AdminDashboard() {
  const navigate = useNavigate()
  const [tab, setTab] = useState<Tab>('overview')
  const [refreshKey, setRefreshKey] = useState(0)

  // Phase 6 — cross-dashboard sync: a patient_status change made by
  // another worker/process (e.g. a Doctor/Nurse-visible action, or this
  // same Admin from a second tab) remounts AdminOverview the same way
  // AdmitPatientForm's onAdmitted already does below.
  useDashboardEvents((event) => {
    if (event.event === 'patient_status' || event.event === 'instruction') {
      setRefreshKey(k => k + 1)
    }
  })

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center max-w-7xl mx-auto">
          <div className="flex items-center gap-3">
            <ShieldCheck className="text-blue-600" size={24} />
            <div>
              <h1 className="text-lg font-bold text-gray-800">MediSense AI — Admin</h1>
              <p className="text-xs text-gray-400">Central control surface</p>
            </div>
          </div>
          <div className="flex gap-4 items-center">
            <UserBadge />
            <button
              onClick={() => navigate('/?legacy=1')}
              className="flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm hover:bg-gray-50"
            >
              <Activity size={16} />
              Legacy Admin/Nurse View
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={
                'flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 -mb-px ' +
                (tab === id
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700')
              }
            >
              <Icon size={15} />
              {label}
            </button>
          ))}
        </div>

        {tab === 'overview' && <AdminOverview key={refreshKey} />}
        {tab === 'admit' && (
          <AdmitPatientForm
            onAdmitted={() => {
              setRefreshKey(k => k + 1)
              setTab('overview')
            }}
          />
        )}
        {tab === 'staff' && <StaffAssignmentPanel />}
      </div>
    </div>
  )
}