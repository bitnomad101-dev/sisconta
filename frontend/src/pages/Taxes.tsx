import { FormEvent, useMemo, useState } from 'react'
import { Calculator, Plus, TrendingUp } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, CardHeader, PageHeader, Spinner, Button, Input, Select, Field, Badge, EmptyState, Alert, Modal, StatCard } from '../components/ui'
import { money, date, today } from '../utils/format'
import type { Tax, TaxScale } from '../types'

const typeLabel: Record<string, string> = {
  SALES: 'Ventas', SERVICES: 'Servicios', PROFIT: 'Utilidades', LABOR: 'Fuerza de trabajo',
  SOCIAL_SECURITY: 'Seguridad social', SPECIAL_SS: 'Contribución especial', LOCAL: 'Desarrollo local',
  PERSONAL_INCOME: 'Ingresos personales', WITHHOLDING: 'Retención', OTHER: 'Otro',
}

export default function Taxes() {
  const companyId = useCompanyId()
  const monthStart = today().slice(0, 8) + '01'
  const { data, loading, reload } = useApi<{ results: Tax[] } | Tax[]>(companyId ? `/taxes/taxes/?company=${companyId}` : null, [companyId])
  const { data: scaleData } = useApi<{ results: TaxScale[] } | TaxScale[]>('/taxes/scales/')
  const { data: sumData, reload: reloadSummary } = useApi<any>(companyId ? `/taxes/summary/?company=${companyId}&start=${monthStart}&end=${today()}` : null, [companyId])
  const { data: declData, reload: reloadDecl } = useApi<{ results: any[] } | any[]>(companyId ? `/taxes/declarations/?company=${companyId}` : null, [companyId])
  const taxes = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const scales = useMemo(() => Array.isArray(scaleData) ? scaleData : scaleData?.results ?? [], [scaleData])
  const declarations = useMemo(() => Array.isArray(declData) ? declData : declData?.results ?? [], [declData])
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ tax: '', period_start: monthStart, period_end: today(), base_amount: '', amount: '', due_date: '', notes: '' })
  const [selectedScale, setSelectedScale] = useState<TaxScale | null>(null)

  async function save(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/taxes/declarations/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, tax: Number(form.tax), period_start: form.period_start,
          period_end: form.period_end, base_amount: form.base_amount || '0',
          rate: taxes.find((t) => t.id === Number(form.tax))?.rate ?? '0',
          amount: form.amount || '0', due_date: form.due_date || null, notes: form.notes,
        }),
      })
      setOpen(false); reloadDecl()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  const salesTax = taxes.filter((t) => ['SALES', 'SERVICES', 'LOCAL'].includes(t.tax_type))
  const payrollTax = taxes.filter((t) => ['LABOR', 'SOCIAL_SECURITY', 'SPECIAL_SS', 'PERSONAL_INCOME'].includes(t.tax_type))

  return (
    <div>
      <PageHeader title="Impuestos y contribuciones" subtitle="Régimen tributario MIPYME · Resolución 306/2023 y normativa vigente"
        actions={<CanWrite><Button onClick={() => { setOpen(true); setError('') }}><Plus size={16} /> Registrar declaración</Button></CanWrite>} />

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Impuesto ventas del mes" value={money(sumData?.total_sales_tax ?? 0)} hint={`${date(monthStart)} – ${date(today())}`} icon={<Calculator size={20} />} tone="green" />
        <StatCard label="Tasas configuradas" value={String(taxes.length)} hint="Ventas, nómina y utilidades" icon={<TrendingUp size={20} />} tone="blue" />
        <StatCard label="Declaraciones" value={String(declarations.length)} hint="Histórico registrado" icon={<Calculator size={20} />} tone="violet" />
        <StatCard label="Escalas progresivas" value={String(scales.length)} hint="IIP mensual y anual" icon={<TrendingUp size={20} />} tone="amber" />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Tasas vigentes" subtitle="Configurables por empresa" />
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Código</th><th>Impuesto</th><th>Tipo</th><th className="text-right">Tasa</th><th>Base</th><th>Incluido en precio</th></tr></thead>
              <tbody>
                {taxes.map((t) => (
                  <tr key={t.id}>
                    <td className="font-mono text-xs font-semibold">{t.code}</td>
                    <td>{t.name}</td>
                    <td><Badge tone="blue">{typeLabel[t.tax_type] ?? t.tax_type}</Badge></td>
                    <td className="text-right font-semibold">{Number(t.rate).toFixed(2)}%</td>
                    <td className="text-xs text-slate-500 dark:text-slate-400">{t.base}</td>
                    <td>{t.price_included ? <Badge tone="green">Sí</Badge> : <Badge>No</Badge>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <CardHeader title="Resumen del mes" subtitle="Por tipo de impuesto" />
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(sumData?.sales_taxes ?? []).map((r: any) => (
              <div key={r.tax__id} className="flex items-center justify-between px-5 py-3">
                <div><p className="text-sm font-medium">{r.tax__name}</p><p className="text-xs text-slate-400">Base {money(r.base)}</p></div>
                <p className="font-semibold">{money(r.tax_amount)}</p>
              </div>
            ))}
            {(!sumData?.sales_taxes || sumData.sales_taxes.length === 0) && <p className="px-5 py-8 text-sm text-slate-500 dark:text-slate-400">Sin ventas con impuestos este mes.</p>}
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader title="Escalas del impuesto sobre ingresos personales" subtitle="Ley 174/2024, mantenida por Ley 181/2025" />
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {scales.map((s) => (
              <button key={s.id} onClick={() => setSelectedScale(s)} className="flex w-full items-center justify-between px-5 py-3 text-left hover:bg-slate-50 dark:hover:bg-slate-800">
                <div><p className="text-sm font-medium">{s.name}</p><p className="text-xs text-slate-400">{s.kind === 'MONTHLY' ? 'Retención mensual' : 'Liquidación anual'} · Mínimo exento {money(s.exempt_minimum)}</p></div>
                <span className="text-sm font-semibold text-brand-600">{s.brackets.length} tramos</span>
              </button>
            ))}
          </div>
        </Card>

        <Card>
          <CardHeader title="Declaraciones registradas" />
          {declarations.length === 0 ? <EmptyState title="Sin declaraciones" description="Registre sus liquidaciones mensuales y anuales." /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Impuesto</th><th>Período</th><th className="text-right">Importe</th><th>Estado</th></tr></thead>
                <tbody>
                  {declarations.map((d: any) => (
                    <tr key={d.id}><td>{d.tax_name}</td><td className="text-slate-500 dark:text-slate-400">{date(d.period_start)} – {date(d.period_end)}</td><td className="text-right font-semibold">{money(d.amount)}</td><td><Badge tone={d.status === 'PAID' ? 'green' : 'amber'}>{d.status}</Badge></td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Registrar declaración de impuesto">
        <form onSubmit={save} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Impuesto">
            <Select required value={form.tax} onChange={(e) => setForm({ ...form, tax: e.target.value })}>
              <option value="">Seleccione…</option>
              {taxes.map((t) => <option key={t.id} value={t.id}>{t.code} · {t.name}</option>)}
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Inicio período"><Input type="date" value={form.period_start} onChange={(e) => setForm({ ...form, period_start: e.target.value })} /></Field>
            <Field label="Fin período"><Input type="date" value={form.period_end} onChange={(e) => setForm({ ...form, period_end: e.target.value })} /></Field>
            <Field label="Base imponible"><Input type="number" step="0.01" value={form.base_amount} onChange={(e) => setForm({ ...form, base_amount: e.target.value })} /></Field>
            <Field label="Importe a pagar"><Input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} /></Field>
            <Field label="Vencimiento"><Input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} /></Field>
            <Field label="Notas"><Input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Guardar declaración</Button></div>
        </form>
      </Modal>

      <Modal open={!!selectedScale} onClose={() => setSelectedScale(null)} title={selectedScale?.name ?? ''} wide>
        {selectedScale && (
          <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700">
            <table className="table-base">
              <thead><tr><th>Desde</th><th>Hasta</th><th className="text-right">Tasa</th></tr></thead>
              <tbody>
                {selectedScale.brackets.map((b) => (
                  <tr key={b.id}><td>{money(b.lower_bound)}</td><td>{b.upper_bound ? money(b.upper_bound) : 'En adelante'}</td><td className="text-right font-semibold">{Number(b.rate)}%</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Modal>
    </div>
  )
}
