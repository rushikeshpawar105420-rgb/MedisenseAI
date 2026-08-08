import { useEffect, useState, useCallback } from 'react'

export function usePolling<T>(
  fn: () => Promise<T>,
  interval: number = 30000
) {
  const [data, setData]       = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState<string | null>(null)

  const fetch = useCallback(() => {
    fn()
      .then(d => { setData(d); setLoading(false); setError(null) })
      .catch(() => setError('Failed to fetch'))
  }, [])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, interval)
    return () => clearInterval(id)
  }, [fetch, interval])

  return { data, loading, error, refetch: fetch }
}