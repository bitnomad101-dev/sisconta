import { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './hooks/useAuth'
import AppLayout from './layouts/AppLayout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Accounts from './pages/Accounts'
import Journal from './pages/Journal'
import JournalEntryForm from './pages/JournalEntryForm'
import Contacts from './pages/Contacts'
import Invoices from './pages/Invoices'
import InvoiceForm from './pages/InvoiceForm'
import Products from './pages/Products'
import Inventory from './pages/Inventory'
import Taxes from './pages/Taxes'
import PayrollPage from './pages/Payroll'
import Assets from './pages/Assets'
import Banking from './pages/Banking'
import Crypto from './pages/Crypto'
import Reports from './pages/Reports'
import Settings from './pages/Settings'
import UsersPage from './pages/Users'
import { Spinner } from './components/ui'

function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center"><Spinner label="Cargando Sisconta…" /></div>
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

function AdminOnly({ children }: { children: ReactNode }) {
  const { isAdmin, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center"><Spinner label="Cargando…" /></div>
  if (!isAdmin) return <Navigate to="/" replace />
  return <>{children}</>
}

function WriteOnly({ children }: { children: ReactNode }) {
  const { canWrite, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center"><Spinner label="Cargando…" /></div>
  if (!canWrite) return <Navigate to="/" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Protected><AppLayout /></Protected>}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/contabilidad/cuentas" element={<Accounts />} />
          <Route path="/contabilidad/asientos" element={<Journal />} />
          <Route path="/contabilidad/asientos/nuevo" element={<WriteOnly><JournalEntryForm /></WriteOnly>} />
          <Route path="/terceros" element={<Contacts />} />
          <Route path="/facturacion/ventas" element={<Invoices type="SALE" />} />
          <Route path="/facturacion/ventas/nueva" element={<WriteOnly><InvoiceForm type="SALE" /></WriteOnly>} />
          <Route path="/facturacion/compras" element={<Invoices type="PURCHASE" />} />
          <Route path="/facturacion/compras/nueva" element={<WriteOnly><InvoiceForm type="PURCHASE" /></WriteOnly>} />
          <Route path="/inventario/productos" element={<Products />} />
          <Route path="/inventario/movimientos" element={<Inventory />} />
          <Route path="/nomina" element={<PayrollPage />} />
          <Route path="/activos" element={<Assets />} />
          <Route path="/bancos" element={<Banking />} />
          <Route path="/cripto" element={<Crypto />} />
          <Route path="/impuestos" element={<Taxes />} />
          <Route path="/reportes" element={<Reports />} />
          <Route path="/configuracion" element={<Settings />} />
          <Route path="/configuracion/usuarios" element={<AdminOnly><UsersPage /></AdminOnly>} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
