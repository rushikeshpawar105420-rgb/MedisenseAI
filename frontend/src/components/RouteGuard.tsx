import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth, type Role } from '../context/AuthContext'

interface RouteGuardProps {
  children: ReactNode
  /** If provided, only these roles may view this route. Others are redirected to their own home. */
  allowedRoles?: Role[]
  /**
   * Phase 3 fix: if set, an ADMIN landing on THIS route (e.g. "/") is bounced
   * forward to their dedicated dashboard instead of silently rendering the
   * legacy shared page — closes the gap where an admin session that never
   * went through the Login redirect (hot reload, bookmark, back button, a
   * stale tab left open on "/") would keep showing the old UI forever.
   * Append "?legacy=1" to the URL to intentionally view the wrapped page
   * anyway (used by AdminDashboard's "Legacy Admin/Nurse View" button).
   */
  
  adminHome?: string
  /**
   * Phase 5: same bounce pattern as adminHome, but for NURSE landing on
   * the shared "/" route — sends her to the dedicated Nurse Dashboard
   * instead of the legacy shared page. "?legacy=1" still opts out.
   */
  nurseHome?: string
}

function homeRouteForRole(role: Role) {
  if (role === 'ADMIN') return '/admin/dashboard'
  if (role === 'DOCTOR') return '/doctor/dashboard'
  if (role === 'NURSE') return '/nurse/dashboard'
  return '/'
}

export default function RouteGuard({ children, allowedRoles, adminHome, nurseHome }: RouteGuardProps) {
  const { isAuthenticated, user } = useAuth()
  const location = useLocation()

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Wrong dashboard for this role — send them to the one they're allowed to use.
    return <Navigate to={homeRouteForRole(user.role)} replace />
  }

  const wantsLegacyView = new URLSearchParams(location.search).get('legacy') === '1'
  
  if (adminHome && user.role === 'ADMIN' && !wantsLegacyView) {
    return <Navigate to={adminHome} replace />
  }

  if (nurseHome && user.role === 'NURSE' && !wantsLegacyView) {
    return <Navigate to={nurseHome} replace />
  }

  return <>{children}</>
}