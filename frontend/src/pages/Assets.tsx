import { FormEvent, useMemo, useState } from 'react'
import { Plus, Landmark, Trash2, TrendingDown } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, StatCard } from '../components/ui'
import { money, date, today, statusLabel } from '../utils/format'
import type { FixedAsset } from '../types'

const blank = { code: '', name: '', category: '', acquisition_date: today(), acquisition_cost: '0', residual_value: '0', useful_life_years: '5', method: 'STRAIGHT_LINE', status: 'ACTIVE' }

export default function Assets() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: FixedAsset[] } | FixedAsset[]>(companyId ? `/assets/fixed-assets/?company=${companyId}` : null, [companyId])
  const assets = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const [open, setOpen] = useState(false)
  const [depAsset, setDepAsset] = useState<FixedAsset | null>(null)
  const [disposeAsset, setDisposeAsset] = useState<FixedAsset | null>(null)
  const [form, setForm] = useState<any>(blank)
  const [depForm, setDepForm] = useState({ year: String(new Date().getFullYear()), month: String(new Date().getMonth() + 1), date: today() })
  const [dispForm, setDispForm] = useState({ date: today(), proceeds: '0', reason: '' })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const totalCost = assets.reduce((s, a) => s + Number(a.acquisition_cost), 0)
  const totalBook = assets.reduce((s, a) => s + Number(a.book_value), 0)
  const totalDep = assets.reduce((s, a) => s + Number(a.accumulated_depreciation), 0)

  async function create(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/assets/fixed-assets/', { method: 'POST', body: JSON.stringify({ ...form, company: companyId, useful_life_years: Number(form.useful_life_years) }) })
      setOpen(false); setForm(blank); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function depreciate(e: FormEvent) {
    e.preventDefault(); if (!depAsset) return
    setSaving(true); setError('')
    try {
      await api(`/assets/fixed-assets/${depAsset.id}/depreciate/`, { method: 'POST', body: JSON.stringify({ year: Number(depForm.year), month: Number(depForm.month), date: depForm.date }) })
      setDepAsset(null); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function dispose(e: FormEvent) {
    e.preventDefault(); if (!disposeAsset) return
    setSaving(true); setError('')
    try {
      await api(`/assets/fixed-assets/${disposeAsset.id}/dispose/`, { method: 'POST', body: JSON.stringify({ date: dispForm.date, proceeds: dispForm.proceeds, reason: dispForm.reason }) })
      setDisposeAsset(null); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Activos fijos" subtitle="Control, depreciación y baja de activos tangibles e intangibles"
        actions={<CanWrite><Button onClick={() => { setOpen(true); setError('') }}><Plus size={16} /> Nuevo activo</Button></CanWrite>} />
      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Costo de adquisición" value={money(totalCost)} icon={<Landmark size={20} />} tone="blue" />
        <StatCard label="Depreciación acumulada" value={money(totalDep)} icon={<TrendingDown size={20} />} tone="amber" />
        <StatCard label="Valor en libros" value={money(totalBook)} icon={<Landmark size={20} />} tone="green" />
        <StatCard label="Activos registrados" value={String(assets.length)} icon={<Landmark size={20} />} tone="violet" />
      </div>
      <Card>
        {assets.length === 0 ? <EmptyState title="Sin activos fijos" description="Registre sus activos para calcular la depreciación mensual." action={<Button onClick={() => setOpen(true)}><Plus size={16} /> Nuevo activo</Button>} /> : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Código</th><th>Activo</th><th>Categoría</th><th>Adquisición</th><th className="text-right">Costo</th><th className="text-right">Dep. acum.</th><th className="text-right">Valor libros</th><th>Estado</th><th></th></tr></thead>
              <tbody>
                {assets.map((a) => (
                  <tr key={a.id}>
                    <td className="font-mono text-xs font-semibold">{a.code}</td>
                    <td className="font-medium">{a.name}</td>
                    <td className="text-slate-500 dark:text-slate-400">{a.category || '—'}</td>
                    <td className="text-slate-500 dark:text-slate-400">{date(a.acquisition_date)}</td>
                    <td className="text-right tabular-nums">{money(a.acquisition_cost)}</td>
                    <td className="text-right tabular-nums">{money(a.accumulated_depreciation)}</td>
                    <td className="text-right font-semibold tabular-nums">{money(a.book_value)}</td>
                    <td><Badge tone={a.status === 'ACTIVE' ? 'green' : a.status === 'DISPOSED' ? 'red' : 'slate'}>{statusLabel[a.status] ?? a.status}</Badge></td>
                    <td>
                      <div className="flex justify-end gap-1">
                        {a.status === 'ACTIVE' && <button onClick={() => { setDepAsset(a); setError('') }} className="rounded-lg p-1.5 text-slate-400 hover:bg-blue-50 hover:text-blue-600" title="Depreciar"><TrendingDown size={16} /></button>}
                        {a.status !== 'DISPOSED' && <button onClick={() => { setDisposeAsset(a); setDispForm({ date: today(), proceeds: '0', reason: '' }); setError('') }} className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600" title="Dar de baja"><Trash2 size={16} /></button>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title="Nuevo activo fijo" wide>
        <form onSubmit={create} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Código"><Input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} /></Field>
            <Field label="Nombre"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Categoría"><Input value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} /></Field>
            <Field label="Fecha de adquisición"><Input type="date" value={form.acquisition_date} onChange={(e) => setForm({ ...form, acquisition_date: e.target.value })} /></Field>
            <Field label="Costo de adquisición"><Input type="number" step="0.01" value={form.acquisition_cost} onChange={(e) => setForm({ ...form, acquisition_cost: e.target.value })} /></Field>
            <Field label="Valor residual"><Input type="number" step="0.01" value={form.residual_value} onChange={(e) => setForm({ ...form, residual_value: e.target.value })} /></Field>
            <Field label="Vida útil (años)"><Input type="number" min="1" value={form.useful_life_years} onChange={(e) => setForm({ ...form, useful_life_years: e.target.value })} /></Field>
            <Field label="Método"><Select value={form.method} onChange={(e) => setForm({ ...form, method: e.target.value })}><option value="STRAIGHT_LINE">Línea recta</option></Select></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Crear activo</Button></div>
        </form>
      </Modal>

      <Modal open={!!depAsset} onClose={() => setDepAsset(null)} title={`Depreciar ${depAsset?.name ?? ''}`}>
        <form onSubmit={depreciate} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <p className="rounded-xl bg-slate-50 dark:bg-slate-950 p-3 text-sm text-slate-600 dark:text-slate-300">Depreciación mensual calculada: <strong>{money(depAsset?.monthly_depreciation ?? 0)}</strong></p>
          <div className="grid grid-cols-3 gap-3">
            <Field label="Año"><Input type="number" value={depForm.year} onChange={(e) => setDepForm({ ...depForm, year: e.target.value })} /></Field>
            <Field label="Mes"><Input type="number" min="1" max="12" value={depForm.month} onChange={(e) => setDepForm({ ...depForm, month: e.target.value })} /></Field>
            <Field label="Fecha"><Input type="date" value={depForm.date} onChange={(e) => setDepForm({ ...depForm, date: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setDepAsset(null)}>Cancelar</Button><Button type="submit" loading={saving}>Registrar depreciación</Button></div>
        </form>
      </Modal>

      <Modal open={!!disposeAsset} onClose={() => setDisposeAsset(null)} title={`Dar de baja ${disposeAsset?.name ?? ''}`}>
        <form onSubmit={dispose} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Fecha de baja"><Input type="date" value={dispForm.date} onChange={(e) => setDispForm({ ...dispForm, date: e.target.value })} /></Field>
            <Field label="Importe de venta"><Input type="number" step="0.01" value={dispForm.proceeds} onChange={(e) => setDispForm({ ...dispForm, proceeds: e.target.value })} /></Field>
          </div>
          <Field label="Motivo"><Input value={dispForm.reason} onChange={(e) => setDispForm({ ...dispForm, reason: e.target.value })} /></Field>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setDisposeAsset(null)}>Cancelar</Button><Button variant="danger" type="submit" loading={saving}>Dar de baja</Button></div>
        </form>
      </Modal>
    </div>
  )
}
