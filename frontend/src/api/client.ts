const BASE = import.meta.env.VITE_API_URL || '/api/v1'

export class ApiError extends Error {
  status: number
  data: unknown
  constructor(message: string, status: number, data: unknown) {
    super(message)
    this.status = status
    this.data = data
  }
}

function token() {
  return localStorage.getItem('sisconta_token')
}

export function setToken(value: string | null) {
  if (value) localStorage.setItem('sisconta_token', value)
  else localStorage.removeItem('sisconta_token')
}

export function getToken() {
  return token()
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (!headers.has('Content-Type') && options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (token()) headers.set('Authorization', `Token ${token()}`)
  const res = await fetch(`${BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    setToken(null)
    if (!window.location.pathname.startsWith('/login')) window.location.href = '/login'
  }
  if (!res.ok) {
    let data: any = null
    const text = await res.text()
    try { data = text ? JSON.parse(text) : null } catch { data = text }
    const message = data?.detail || (typeof data === 'object' ? Object.values(data).flat().join(' ') : data) || `Error ${res.status}`
    throw new ApiError(String(message), res.status, data)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export function qs(params: Record<string, string | number | undefined | null>) {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') search.set(k, String(v))
  })
  const s = search.toString()
  return s ? `?${s}` : ''
}

export function getList<T>(path: string): Promise<T[]> {
  return api<any>(path).then((data) => (Array.isArray(data) ? data : data.results ?? []))
}
