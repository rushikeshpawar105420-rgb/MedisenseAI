/**
 * SendMessageModal.tsx
 * =====================
 * Nurse sends a message to a doctor or admin. Same instructions table as
 * the doctor-side SendInstructionModal/BroadcastMessageModal (Phase 4).
 */

import { useState } from 'react'
import { X, Send } from 'lucide-react'
import { sendNurseInstruction } from '../../services/nurseApi'
import type { NurseRecipientRole } from '../../types/nurse'

interface Props {
  onClose: () => void
}

export default function SendMessageModal({ onClose }: Props) {
  const [recipientRole, setRecipientRole] = useState<NurseRecipientRole>('DOCTOR')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sent, setSent] = useState(false)

  const handleSubmit = async () => {
    if (!message.trim()) {
      setError('Message cannot be blank.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await sendNurseInstruction({ message: message.trim(), recipient_role: recipientRole })
      setSent(true)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Failed to send message.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/30 flex items-center justify-center z-50 px-4">
      <div className="bg-white rounded-xl border border-gray-200 shadow-lg w-full max-w-md p-5">
        <div className="flex items-start justify-between mb-3">
          <h3 className="font-semibold text-gray-800">Send Message</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X size={18} />
          </button>
        </div>

        {sent ? (
          <div className="py-6 text-center">
            <p className="text-green-600 font-medium">Message sent.</p>
            <button
              onClick={onClose}
              className="mt-3 text-sm text-gray-500 hover:text-gray-700 px-3 py-1.5 rounded-lg border border-gray-200"
            >
              Close
            </button>
          </div>
        ) : (
          <>
            <label className="text-xs text-gray-500 font-medium">Send to</label>
            <div className="flex gap-2 mt-1 mb-3">
              {(['DOCTOR', 'ADMIN'] as NurseRecipientRole[]).map(role => (
                <button
                  key={role}
                  onClick={() => setRecipientRole(role)}
                  className={`text-xs px-3 py-1.5 rounded-lg border ${
                    recipientRole === role
                      ? 'bg-blue-50 border-blue-300 text-blue-700 font-semibold'
                      : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                  }`}
                >
                  {role}
                </button>
              ))}
            </div>

            <label className="text-xs text-gray-500 font-medium">Message</label>
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              maxLength={1000}
              rows={4}
              className="mt-1 w-full text-sm border border-gray-200 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-blue-200"
              placeholder="Message to a doctor or admin…"
            />

            {error && <p className="text-xs text-red-500 mt-2">{error}</p>}

            <div className="flex justify-end gap-2 mt-4">
              <button
                onClick={onClose}
                className="text-xs text-gray-500 hover:text-gray-700 px-3 py-2 rounded-lg border border-gray-200"
              >
                Cancel
              </button>
              <button
                onClick={handleSubmit}
                disabled={submitting}
                className="flex items-center gap-1.5 text-xs bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white px-3 py-2 rounded-lg"
              >
                <Send size={13} />
                {submitting ? 'Sending…' : 'Send'}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}