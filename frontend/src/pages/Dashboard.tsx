import { Link } from 'react-router-dom'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend } from 'recharts'
import { ArrowUpRight, ArrowDownRight, Banknote, Wallet, Package, Users, Plus, FileText, Receipt, AlertTriangle } from 'lucide-react'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, CardHeader, PageHeader, Spinner, StatCard, Badge, EmptyState, Button } from '../components/ui'
import { money, number, date, statusLabel } from '../utils/format'

export default function Dashboard() {
  const companyId = useCompanyId()
  const { data, loading } = useApi<any>(companyId ? `/dashboard/?company=${companyId}` : null, [companyId])

  if (loading) return <Spinner />
  if (!data) return <EmptyState title="No hay empresa seleccionada" description="Cree o seleccione una empresa para comenzar." />

  const k = data.kpis
  const chartData = data.series.map((s: any) => ({
    name: new Date(s.month + '-01T00:00:00').toLocaleDateString('es-CU', { month: 'short' }),
    Ingresos: s.income, Gastos: s.expense,
  }))

  return (
    <div>
      <PageHeader title="Panel de control" subtitle={`Resumen financiero de ${data.company.name}`}
        actions={<>
          <Link to="/facturacion/ventas/nueva"><Button><Plus size={16} /> Nueva factura</Button></Link>
          <Link to="/contabilidad/asientos/nuevo"><Button variant="secondary"><FileText size={16} /> Nuevo asiento</Button></Link>
        </>} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Ventas del mes" value={money(k.sales_month)} hint={`Año: ${money(k.sales_year)}`} icon={<Receipt size={20} />} tone="green" />
        <StatCard label="Por cobrar" value={money(k.receivables)} hint={`${data.alerts.overdue_invoices} facturas vencidas`} icon={<Users size={20} />} tone="blue" />
        <StatCard label="Por pagar" value={money(k.payables)} hint="Saldo a proveedores" icon={<Wallet size={20} />} tone="amber" />
        <StatCard label="Disponible (caja/banco)" value={money(k.cash)} hint="Saldo según libros" icon={<Banknote size={20} />} tone="violet" />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Ingresos vs. gastos" subtitle="Últimos 6 meses" />
          <div className="h-80 p-4">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="income" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="expense" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(v: any) => money(v)} contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }} />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="Ingresos" stroke="#10b981" strokeWidth={2.5} fill="url(#income)" />
                <Area type="monotone" dataKey="Gastos" stroke="#f43f5e" strokeWidth={2} fill="url(#expense)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Tasas de cambio" subtitle="Referencia contra CUP" />
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.rates.length === 0 && <p className="px-5 py-6 text-sm text-slate-500 dark:text-slate-400">Sin tasas registradas.</p>}
              {data.rates.map((r: any) => (
                <div key={r.code} className="flex items-center justify-between px-5 py-3">
                  <div>
                    <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">{r.code}</p>
                    <p className="text-xs text-slate-400">{r.source} · {date(r.date)}</p>
                  </div>
                  <p className="text-sm font-bold text-slate-900 dark:text-slate-100">{number(r.rate, 2)} <span className="text-xs font-normal text-slate-400">CUP</span></p>
                </div>
              ))}
            </div>
          </Card>
          <Card>
            <CardHeader title="Inventario y tributos" />
            <div className="space-y-3 p-5">
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-500 dark:text-slate-400"><Package size={15} /> Valor del inventario</span>
                <span className="font-semibold text-slate-900 dark:text-slate-100">{money(k.inventory_value)}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-500 dark:text-slate-400"><AlertTriangle size={15} /> Impuestos del mes</span>
                <span className="font-semibold text-slate-900 dark:text-slate-100">{money(k.tax_month)}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-500 dark:text-slate-400"><ArrowDownRight size={15} /> Compras del mes</span>
                <span className="font-semibold text-slate-900 dark:text-slate-100">{money(k.purchases_month)}</span>
              </div>
            </div>
          </Card>
        </div>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Facturas recientes" actions={<Link to="/facturacion/ventas" className="text-sm font-semibold text-brand-600 hover:text-brand-700">Ver todas</Link>} />
          {data.recent_invoices.length === 0 ? <EmptyState title="Aún no hay facturas" description="Registre su primera venta o compra." action={<Link to="/facturacion/ventas/nueva"><Button><Plus size={16} /> Nueva factura</Button></Link>} /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Número</th><th>Tercero</th><th>Fecha</th><th>Estado</th><th className="text-right">Total</th></tr></thead>
                <tbody>
                  {data.recent_invoices.map((inv: any) => (
                    <tr key={inv.id}>
                      <td className="font-semibold text-slate-900 dark:text-slate-100">{inv.number}</td>
                      <td>{inv.contact}</td>
                      <td className="text-slate-500 dark:text-slate-400">{date(inv.date)}</td>
                      <td><Badge tone={inv.status === 'PAID' ? 'green' : inv.status === 'PARTIAL' ? 'amber' : 'blue'}>{statusLabel[inv.status] ?? inv.status}</Badge></td>
                      <td className="text-right font-semibold">{money(inv.total, inv.currency)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card>
          <CardHeader title="Accesos rápidos" />
          <div className="grid grid-cols-2 gap-3 p-5">
            {[
              { to: '/facturacion/ventas/nueva', label: 'Facturar', icon: Receipt },
              { to: '/contabilidad/asientos/nuevo', label: 'Asiento', icon: FileText },
              { to: '/nomina', label: 'Nómina', icon: Users },
              { to: '/reportes', label: 'Reportes', icon: ArrowUpRight },
            ].map((a) => {
              const Icon = a.icon
              return (
                <Link key={a.to} to={a.to} className="flex flex-col items-center gap-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-800/40 px-3 py-4 text-sm font-medium text-slate-700 dark:text-slate-200 transition hover:border-brand-200 hover:bg-brand-50/40 hover:text-brand-700">
                  <Icon size={20} /> {a.label}
                </Link>
              )
            })}
          </div>
        </Card>
      </div>
    </div>
  )
}
