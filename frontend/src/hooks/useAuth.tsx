import { createContext, useContext, useEffect, useMemo, useState, ReactNode } from 'react'
import { api, setToken, getToken } from '../api/client'
import type { User, Company } from '../types'

export type Role = 'admin' | 'accountant' | 'viewer' | null

interface AuthState {
  user: User | null
  companies: Company[]
  company: Company | null
  role: Role
  canWrite: boolean
  isAdmin: boolean
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  selectCompany: (id: number) => void
  refresh: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [companies, setCompanies] = useState<Company[]>([])
  const [companyId, setCompanyId] = useState<number | null>(() => {
    const stored = localStorage.getItem('sisconta_company')
    return stored ? Number(stored) : null
  })
  const [loading, setLoading] = useState(true)

  async function loadCompanies() {
    const list = await api<Company[] | { results: Company[] }>('/companies/')
    const arr = Array.isArray(list) ? list : list.results ?? []
    setCompanies(arr)
    // La empresa guardada puede no existir o no estar accesible para este usuario.
    if (!arr.some((c) => c.id === companyId)) {
      const next = arr[0]?.id ?? null
      setCompanyId(next)
      if (next) localStorage.setItem('sisconta_company', String(next))
      else localStorage.removeItem('sisconta_company')
    }
    return arr
  }

  async function refresh() {
    if (!getToken()) { setLoading(false); return }
    try {
      const me = await api<User>('/auth/me/')
      setUser(me)
      await loadCompanies()
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { refresh() }, [])

  async function login(username: string, password: string) {
    const res = await api<{ token: string; user: User }>('/auth/login/', {
      method: 'POST', body: JSON.stringify({ username, password }),
    })
    setToken(res.token)
    setUser(res.user)
    const list = await loadCompanies()
    if (!companyId && list.length) {
      setCompanyId(list[0].id)
      localStorage.setItem('sisconta_company', String(list[0].id))
    }
  }

  async function logout() {
    try { await api('/auth/logout/', { method: 'POST' }) } catch {}
    setToken(null)
    setUser(null)
    setCompanies([])
    setCompanyId(null)
    localStorage.removeItem('sisconta_company')
  }

  function selectCompany(id: number) {
    setCompanyId(id)
    localStorage.setItem('sisconta_company', String(id))
  }

  const company = useMemo(() => companies.find((c) => c.id === companyId) ?? null, [companies, companyId])
  const role = useMemo<Role>(() => {
    if (!user || !companyId) return null
    if (user.is_superuser) return 'admin'
    const m = user.companies?.find((c) => c.id === companyId)
    return (m?.role as Role) ?? null
  }, [user, companyId])
  const canWrite = role === 'admin' || role === 'accountant'
  const isAdmin = role === 'admin'

  return (
    <AuthContext.Provider value={{ user, companies, company, role, canWrite, isAdmin, loading, login, logout, selectCompany, refresh }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth debe usarse dentro de AuthProvider')
  return ctx
}

export function useCompanyId() {
  const { company } = useAuth()
  return company?.id
}
