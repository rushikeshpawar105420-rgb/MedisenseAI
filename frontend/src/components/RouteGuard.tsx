import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth, type Role } from '../context/AuthContext'

interface RouteGuardProps {
  children: ReactNode
  /** If provided, only these roles may view this route. Others are redirected to their own home. */
  allowedRoles?: Role[]
}

function homeRouteForRole(role: Role) {
  return role === 'DOCTOR' || role === 'ADMIN' ? '/doctor/dashboard' : '/'
}

export default function RouteGuard({ children, allowedRoles }: RouteGuardProps) {
  const { isAuthenticated, user } = useAuth()
  const location = useLocation()

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Wrong dashboard for this role — send them to the one they're allowed to use.
    return <Navigate to={homeRouteForRole(user.role)} replace />
  }

  return <>{children}</>
}
