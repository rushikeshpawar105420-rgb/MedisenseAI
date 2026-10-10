import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Activity, Lock } from 'lucide-react'
import { useAuth, type Role } from '../context/AuthContext'


function homeRouteForRole(role: Role) {
  if (role === 'ADMIN') return '/admin/dashboard'
  if (role === 'DOCTOR') return '/doctor/dashboard'
  if (role === 'NURSE') return '/nurse/dashboard'
  return '/'
}

export default function Login() {
  const { login, sessionMessage, clearSessionMessage } = useAuth()
  const navigate = useNavigate()
  const location = useLocation() as { state?: { from?: string } }

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const user = await login(email, password)
      const target = location.state?.from ?? homeRouteForRole(user.role)
      navigate(target, { replace: true })
    } catch (err: any) {
      const detail = err?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Login failed. Check your email and password.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="flex flex-col items-center gap-2 mb-6">
          <Activity className="text-blue-600" size={32} />
          <h1 className="text-xl font-bold text-gray-800">MediSense AI</h1>
          <p className="text-xs text-gray-400">ICU Intelligence Platform</p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-white border border-gray-200 rounded-xl p-6 space-y-4 shadow-sm"
        >
          <div className="flex items-center gap-2 text-gray-700">
            <Lock size={16} />
            <h2 className="text-sm font-semibold">Sign in</h2>
          </div>

          {sessionMessage && (
            <div
              onClick={clearSessionMessage}
              className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 cursor-pointer"
            >
              {sessionMessage}
            </div>
          )}

          {error && (
            <div className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Email</label>
            <input
              type="email"
              required
              autoFocus
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="you@hospital.org"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="••••••••"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-blue-600 text-white rounded-lg py-2 text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
          >
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>

          <p className="text-xs text-gray-400 text-center">
            Accounts are provisioned by an administrator — there is no self-signup.
          </p>
        </form>
      </div>
    </div>
  )
}
