import { LogOut, User as UserIcon } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function UserBadge() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  if (!user) return null

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="flex items-center gap-2 text-xs text-gray-600 border border-gray-200 rounded-lg pl-2 pr-1 py-1">
      <UserIcon size={13} className="text-gray-400" />
      <span>
        Logged in as <span className="font-semibold text-gray-800">{user.full_name}</span> — {user.role}
      </span>
      <button
        onClick={handleLogout}
        title="Log out"
        className="ml-1 p-1 rounded-md hover:bg-gray-100 text-gray-400 hover:text-gray-600"
      >
        <LogOut size={13} />
      </button>
    </div>
  )
}
