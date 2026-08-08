import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { authApi } from '../api/client'
import { setAuthToken, setUnauthorizedHandler } from '../api/client'

export type Role = 'NURSE' | 'DOCTOR' | 'ADMIN'

export interface AuthUser {
  full_name: string
  role: Role
}

interface AuthContextValue {
  token: string | null
  user: AuthUser | null
  isAuthenticated: boolean
  sessionMessage: string | null
  login: (email: string, password: string) => Promise<AuthUser>
  logout: (message?: string) => void
  clearSessionMessage: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

// NOTE: token/user live only in React state (in memory) — intentionally NOT
// persisted to localStorage/sessionStorage. Refreshing the page requires
// logging in again. This is a deliberate trade-off per the security
// requirement to avoid storing JWTs in browser storage.
export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null)
  const [user, setUser] = useState<AuthUser | null>(null)
  const [sessionMessage, setSessionMessage] = useState<string | null>(null)

  const logout = useCallback((message?: string) => {
    setToken(null)
    setUser(null)
    setAuthToken(null)
    setSessionMessage(message ?? null)
  }, [])

  // Wire the axios client's 401 handler to our logout so an expired/invalid
  // token drops the user back to the login screen with an explanatory message
  // instead of the app silently failing.
  useMemo(() => {
    setUnauthorizedHandler(() => logout('Your session has expired. Please log in again.'))
  }, [logout])

  const login = useCallback(async (email: string, password: string) => {
    const { access_token, role, full_name } = await authApi.login(email, password)
    setToken(access_token)
    setAuthToken(access_token)
    const loggedInUser: AuthUser = { full_name, role: role as Role }
    setUser(loggedInUser)
    setSessionMessage(null)
    return loggedInUser
  }, [])

  const clearSessionMessage = useCallback(() => setSessionMessage(null), [])

  const value: AuthContextValue = {
    token,
    user,
    isAuthenticated: !!token && !!user,
    sessionMessage,
    login,
    logout,
    clearSessionMessage,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider')
  return ctx
}
