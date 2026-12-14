import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'

export function useApi<T>(path: string | null, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(!!path)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    if (!path) { setData(null); setLoading(false); return }
    setLoading(true); setError(null)
    try { setData(await api<T>(path)) }
    catch (e: any) { setError(e.message ?? 'Error de carga') }
    finally { setLoading(false) }
  }, [path])

  useEffect(() => { load() }, [path, ...deps])

  return { data, loading, error, reload: load, setData }
}
