/**
 * App.tsx — updated to include Doctor Dashboard routes.
 * Existing Admin routes are untouched.
 *
 * Auth: wrapped in AuthProvider; all routes except /login are behind
 * RouteGuard. Doctor routes are additionally restricted to DOCTOR/ADMIN.
 */

import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import RouteGuard from './components/RouteGuard'

// ── Auth ────────────────────────────────────────────────────────────────
import Login from './pages/Login'

// ── Admin pages (existing, untouched) ─────────────────────────────────────
import Dashboard    from './pages/Dashboard'
import PatientJourney from './pages/PatientJourney'
import Alerts       from './pages/Alerts'

// ── Doctor pages (new) ────────────────────────────────────────────────────
import DoctorDashboard    from './pages/doctor/DoctorDashboard'
import DoctorPatientDetail from './pages/doctor/DoctorPatientDetail'


// ── Admin pages (new, Phase 3) ──────────────────────────────────────────────
import AdminDashboard from './pages/admin/AdminDashboard'

// ── Nurse pages (new, Phase 5) ───────────────────────────────────────────────
import NurseDashboard from './pages/nurse/NurseDashboard'


export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          {/* ── Legacy shared route (now bounces ADMIN and NURSE to their dedicated dashboards) ── */}
          <Route path="/" element={<RouteGuard adminHome="/admin/dashboard" nurseHome="/nurse/dashboard"><Dashboard /></RouteGuard>} />
          <Route path="/patient/:id" element={<RouteGuard><PatientJourney /></RouteGuard>} />
          <Route path="/alerts" element={<RouteGuard><Alerts /></RouteGuard>} />

          {/* ── Doctor routes (new) — DOCTOR/ADMIN only ── */}
          <Route
            path="/doctor/dashboard"
            element={
              <RouteGuard allowedRoles={['DOCTOR', 'ADMIN']}>
                <DoctorDashboard />
              </RouteGuard>
            }
          />
          <Route
            path="/doctor/patient/:patientId"
            element={
              <RouteGuard allowedRoles={['DOCTOR', 'ADMIN']}>
                <DoctorPatientDetail />
              </RouteGuard>
            }
          />

          {/* ── Admin route (new, Phase 3) — ADMIN only ── */}
          <Route
            path="/admin/dashboard"
            element={
              <RouteGuard allowedRoles={['ADMIN']}>
                <AdminDashboard />
              </RouteGuard>
            }
          />

          {/* ── Nurse route (new, Phase 5) — NURSE/ADMIN only ── */}
          <Route
            path="/nurse/dashboard"
            element={
              <RouteGuard allowedRoles={['NURSE', 'ADMIN']}>
                <NurseDashboard />
              </RouteGuard>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}