import { FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Calculator, Loader2 } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { Alert } from '../components/ui'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(e: FormEvent) {
    e.preventDefault()
    setLoading(true); setError('')
    try {
      await login(username, password)
      navigate('/')
    } catch (err: any) {
      setError(err.message || 'No se pudo iniciar sesión')
    } finally { setLoading(false) }
  }

  return (
    <div className="flex min-h-screen">
      <div className="hidden w-1/2 flex-col justify-between bg-gradient-to-br from-brand-800 via-brand-700 to-emerald-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/15 backdrop-blur"><Calculator size={22} /></div>
          <div>
            <p className="text-lg font-bold">Sisconta</p>
            <p className="text-xs text-emerald-100">Contabilidad para MIPYMES cubanas</p>
          </div>
        </div>
        <div className="max-w-lg">
          <h1 className="text-4xl font-bold leading-tight">Toda la contabilidad de tu negocio, en un solo lugar.</h1>
          <p className="mt-4 text-emerald-100/90">
            Contabilidad por partida doble, facturación, inventarios, nómina, activos fijos,
            conciliación bancaria, impuestos y criptoactivos, conforme a la normativa cubana.
          </p>
          <div className="mt-8 grid grid-cols-2 gap-3 text-sm">
            {['Plan de cuentas Res. 494/2016', 'Tasas Segmento I, II y III', 'CxC, CxP y aging', 'Reportes financieros'].map((f) => (
              <div key={f} className="rounded-xl bg-white/10 px-3 py-2.5 backdrop-blur">{f}</div>
            ))}
          </div>
        </div>
        <p className="text-xs text-emerald-100/70">Funciona en su red local, sin depender de internet.</p>
      </div>

      <div className="flex w-full items-center justify-center bg-slate-50 dark:bg-slate-950 p-6 lg:w-1/2">
        <div className="w-full max-w-md">
          <div className="mb-8 lg:hidden">
            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-600 text-white"><Calculator size={22} /></div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Sisconta</h1>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">Iniciar sesión</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Acceda con su usuario del sistema.</p>
          <form onSubmit={submit} className="mt-7 space-y-4">
            {error && <Alert>{error}</Alert>}
            <div>
              <label className="label">Usuario</label>
              <input className="input" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
            </div>
            <div>
              <label className="label">Contraseña</label>
              <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
            </div>
            <button className="btn-primary w-full" disabled={loading}>
              {loading ? <Loader2 size={17} className="animate-spin" /> : null} Entrar
            </button>
          </form>
          <p className="mt-6 text-center text-xs text-slate-400">Demo: admin / admin123 · Cambie la contraseña en producción</p>
        </div>
      </div>
    </div>
  )
}
