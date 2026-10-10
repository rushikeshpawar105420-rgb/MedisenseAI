/**
 * InstructionInbox.tsx
 * =====================
 * Bell-icon dropdown showing the nurse's instruction inbox, with an
 * unread badge and a "Mark as read" action per message. Styling mirrors
 * DoctorAlertPopup.tsx's history panel (Phase 4).
 */

import { useState } from 'react'
import { Bell, X, CheckCircle, Mail, MailOpen } from 'lucide-react'
import type { NurseInstruction } from '../../types/nurse'

interface Props {
  instructions: NurseInstruction[]
  unreadCount: number
  onMarkRead: (id: string) => void
}

function formatTime(iso: string) {
  const s = iso.endsWith('Z') || iso.includes('+') ? iso : iso + 'Z'
  return new Date(s).toLocaleString('en-IN', {
    day: '2-digit', month: 'short',
    hour: '2-digit', minute: '2-digit', hour12: true,
  })
}

export default function InstructionInbox({ instructions, unreadCount, onMarkRead }: Props) {
  const [open, setOpen] = useState(false)

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(v => !v)}
        className="relative flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm hover:bg-gray-50 transition-colors"
      >
        <Bell size={16} />
        Inbox
        {unreadCount > 0 && (
          <span className="absolute -top-1.5 -right-1.5 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center animate-pulse">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-full mt-2 w-96 bg-white border border-gray-200 rounded-xl shadow-xl z-40 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
            <h3 className="font-semibold text-gray-700 text-sm">Instructions</h3>
            <button onClick={() => setOpen(false)}>
              <X size={16} className="text-gray-400 hover:text-gray-600" />
            </button>
          </div>

          <div className="max-h-96 overflow-y-auto divide-y divide-gray-50">
            {instructions.length === 0 ? (
              <div className="py-8 text-center">
                <CheckCircle size={24} className="mx-auto text-green-400 mb-2" />
                <p className="text-sm text-gray-400">No instructions</p>
              </div>
            ) : (
              instructions.map(i => (
                <div key={i.id} className={`px-4 py-3 ${i.read_at ? '' : 'bg-blue-50/40'}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-0.5">
                        {i.read_at
                          ? <MailOpen size={12} className="text-gray-300" />
                          : <Mail size={12} className="text-blue-500" />}
                        <span className="text-xs font-medium text-gray-600">
                          {i.sender_name ?? 'Doctor'}
                        </span>
                        {i.patient_name && (
                          <span className="text-xs text-gray-400">· {i.patient_name}</span>
                        )}
                      </div>
                      <p className="text-sm text-gray-700 mt-0.5">{i.message}</p>
                    </div>
                    <p className="text-xs text-gray-300 flex-shrink-0">{formatTime(i.created_at)}</p>
                  </div>
                  {!i.read_at && (
                    <button
                      onClick={() => onMarkRead(i.id)}
                      className="mt-2 text-xs text-blue-600 hover:text-blue-800 font-medium"
                    >
                      Mark as read
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  )
}