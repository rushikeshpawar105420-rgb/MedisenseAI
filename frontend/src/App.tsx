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

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          {/* ── Admin/nurse routes (unchanged UI, now behind login) ── */}
          <Route path="/" element={<RouteGuard><Dashboard /></RouteGuard>} />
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
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
