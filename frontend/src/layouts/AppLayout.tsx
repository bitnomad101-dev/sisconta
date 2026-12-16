import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, BookOpen, Users, FileText, Package, Receipt, Wallet, Landmark,
  Bitcoin, BarChart3, Settings, LogOut, Menu, X, ChevronDown, Building2, Calculator, Briefcase, Shield, Moon, Sun,
} from 'lucide-react'
import { useAuth } from '../hooks/useAuth'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { section: 'Contabilidad' },
  { to: '/contabilidad/cuentas', label: 'Plan de cuentas', icon: BookOpen },
  { to: '/contabilidad/asientos', label: 'Asientos', icon: FileText },
  { section: 'Operaciones' },
  { to: '/terceros', label: 'Clientes y proveedores', icon: Users },
  { to: '/facturacion/ventas', label: 'Ventas', icon: Receipt },
  { to: '/facturacion/compras', label: 'Compras', icon: Receipt },
  { to: '/inventario/productos', label: 'Productos', icon: Package },
  { to: '/inventario/movimientos', label: 'Inventario', icon: Package },
  { section: 'Gestión' },
  { to: '/nomina', label: 'Nómina', icon: Briefcase },
  { to: '/activos', label: 'Activos fijos', icon: Landmark },
  { to: '/bancos', label: 'Bancos', icon: Wallet },
  { to: '/cripto', label: 'Criptoactivos', icon: Bitcoin },
  { to: '/impuestos', label: 'Impuestos', icon: Calculator },
  { section: 'Análisis' },
  { to: '/reportes', label: 'Reportes', icon: BarChart3 },
  { to: '/configuracion', label: 'Configuración', icon: Settings },
  { to: '/configuracion/usuarios', label: 'Usuarios y roles', icon: Shield, adminOnly: true },
] as const

const roleLabel: Record<string, string> = { admin: 'Administrador', accountant: 'Contador', viewer: 'Consulta' }

export default function AppLayout() {
  const { user, companies, company, role, isAdmin, selectCompany, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const [menu, setMenu] = useState(false)
  const [dark, setDark] = useState(() => localStorage.getItem('sisconta_theme') === 'dark')
  const navigate = useNavigate()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('sisconta_theme', dark ? 'dark' : 'light')
  }, [dark])

  async function doLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Mobile overlay */}
      {open && <div className="fixed inset-0 z-40 bg-slate-900/30 lg:hidden" onClick={() => setOpen(false)} />}
      <aside className={`fixed inset-y-0 left-0 z-50 w-72 transform border-r border-slate-200 bg-white transition-transform dark:border-slate-800 dark:bg-slate-900 lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
              <Calculator size={19} />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight text-slate-900 dark:text-slate-100">Sisconta</p>
              <p className="text-[11px] font-medium text-slate-400 dark:text-slate-500">Contabilidad MIPYME</p>
            </div>
          </div>
          <button className="lg:hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800" onClick={() => setOpen(false)}><X size={18} /></button>
        </div>
        <div className="px-3 py-3">
          <div className="relative">
            <button onClick={() => setMenu((v) => !v)} className="flex w-full items-center gap-2.5 rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2.5 text-left hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:bg-slate-800">
              <Building2 size={16} className="shrink-0 text-slate-400" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-slate-800 dark:text-slate-100">{company?.name ?? 'Seleccionar empresa'}</p>
                <p className="truncate text-[11px] text-slate-400 dark:text-slate-500">{company?.code || 'Sin código'}</p>
              </div>
              <ChevronDown size={15} className="text-slate-400" />
            </button>
            {menu && (
              <div className="absolute left-0 right-0 top-full z-10 mt-1 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg dark:border-slate-700 dark:bg-slate-900">
                {companies.map((c) => (
                  <button key={c.id} onClick={() => { selectCompany(c.id); setMenu(false) }}
                    className={`block w-full px-3 py-2.5 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-800 ${c.id === company?.id ? 'bg-brand-50 font-semibold text-brand-700 dark:bg-brand-900/30 dark:text-brand-300' : 'text-slate-700 dark:text-slate-200'}`}>
                    {c.name}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
        <nav className="h-[calc(100vh-11.5rem)] space-y-0.5 overflow-y-auto px-3 pb-4">
          {nav.map((item, idx) => {
            if ('section' in item) {
              return <p key={idx} className="px-3 pb-1 pt-4 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">{item.section}</p>
            }
            if ((item as any).adminOnly && !isAdmin) return null
            const Icon = item.icon
            return (
              <NavLink key={item.to} to={item.to} end={item.to === '/'} onClick={() => setOpen(false)}
                className={({ isActive }) => `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-300' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-100'}`}>
                <Icon size={17} /> {item.label}
              </NavLink>
            )
          })}
        </nav>
      </aside>

      <div className="lg:pl-72">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/80 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/80 lg:px-8">
          <div className="flex items-center gap-3">
            <button className="lg:hidden rounded-lg p-2 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800" onClick={() => setOpen(true)}><Menu size={20} /></button>
            <div className="hidden sm:block">
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">{company?.trade_name || company?.name}</p>
              <p className="text-xs text-slate-400">{company?.province}{company?.municipality ? ` · ${company.municipality}` : ''}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={() => setDark((v) => !v)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800" title={dark ? 'Modo claro' : 'Modo oscuro'} aria-label={dark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}>
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <div className="hidden text-right sm:block">
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">{user?.first_name || user?.username}</p>
              <p className="text-xs text-slate-400 dark:text-slate-500">{role ? roleLabel[role] : (user?.is_superuser ? 'Administrador' : 'Usuario')}</p>
            </div>
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-100 text-sm font-bold text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
              {(user?.first_name || user?.username || 'U').slice(0, 1).toUpperCase()}
            </div>
            <button onClick={doLogout} className="rounded-xl p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40" title="Cerrar sesión"><LogOut size={18} /></button>
          </div>
        </header>
        <main className="px-4 py-6 lg:px-8 lg:py-8"><Outlet /></main>
      </div>
    </div>
  )
}
