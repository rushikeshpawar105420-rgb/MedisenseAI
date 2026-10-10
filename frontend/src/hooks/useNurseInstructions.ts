/**
 * useNurseInstructions.ts
 * =========================
 * Polls GET /api/nurse/instructions every 8 seconds (tighter than the
 * 30s patient-list poll) so a new doctor instruction shows up within
 * seconds, per Phase 5's verification requirement — without adding a
 * second WebSocket channel.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { getNurseInstructions, markInstructionRead } from '../services/nurseApi'
import type { NurseInstruction } from '../types/nurse'

const POLL_INTERVAL_MS = 8_000

interface UseNurseInstructionsResult {
  instructions: NurseInstruction[]
  unreadCount: number
  loading: boolean
  error: string | null
  markRead: (id: string) => Promise<void>
  refetch: () => void
}

export function useNurseInstructions(): UseNurseInstructionsResult {
  const [instructions, setInstructions] = useState<NurseInstruction[]>([])
  const [loading, setLoading]           = useState(true)
  const [error, setError]               = useState<string | null>(null)
  const abortRef                        = useRef<AbortController | null>(null)

  const fetch = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = new AbortController()

    getNurseInstructions()
      .then((data: NurseInstruction[]) => {
        setInstructions(data)
        setLoading(false)
        setError(null)
      })
      .catch((err: Error) => {
        if (err.name !== 'CanceledError' && err.name !== 'AbortError') {
          setError('Failed to fetch instructions')
          setLoading(false)
        }
      })
  }, [])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, POLL_INTERVAL_MS)
    return () => {
      clearInterval(id)
      abortRef.current?.abort()
    }
  }, [fetch])

  const markRead = useCallback(async (instructionId: string) => {
    // Optimistic update so the badge/UI responds immediately.
    setInstructions(prev =>
      prev.map(i => (i.id === instructionId ? { ...i, read_at: new Date().toISOString() } : i))
    )
    try {
      await markInstructionRead(instructionId)
    } catch {
      fetch() // roll back by re-syncing with the server
    }
  }, [fetch])

  const unreadCount = instructions.filter(i => !i.read_at).length

  return { instructions, unreadCount, loading, error, markRead, refetch: fetch }
}