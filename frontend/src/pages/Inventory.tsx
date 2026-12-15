import { FormEvent, useMemo, useState } from 'react'
import { Plus, Package, ArrowDownLeft, ArrowUpRight } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert } from '../components/ui'
import { money, number, date, today } from '../utils/format'
import type { Product } from '../types'

export default function Inventory() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: any[] } | any[]>(companyId ? `/inventory/movements/?company=${companyId}` : null, [companyId])
  const { data: prodData } = useApi<{ results: Product[] } | Product[]>(companyId ? `/inventory/products/?company=${companyId}` : null, [companyId])
  const { data: whData } = useApi<{ results: any[] } | any[]>(companyId ? `/inventory/warehouses/?company=${companyId}` : null, [companyId])
  const { data: stockData } = useApi<{ results: any[] } | any[]>(companyId ? `/inventory/stock/?company=${companyId}` : null, [companyId])
  const movements = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const products = useMemo(() => Array.isArray(prodData) ? prodData : prodData?.results ?? [], [prodData])
  const warehouses = useMemo(() => Array.isArray(whData) ? whData : whData?.results ?? [], [whData])
  const stock = useMemo(() => Array.isArray(stockData) ? stockData : stockData?.results ?? [], [stockData])
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ product: '', warehouse: '', movement_type: 'IN', date: today(), quantity: '', unit_cost: '', reference: '' })

  function startNew() {
    setForm({ product: '', warehouse: warehouses[0] ? String(warehouses[0].id) : '', movement_type: 'IN', date: today(), quantity: '', unit_cost: '', reference: '' })
    setError(''); setOpen(true)
  }

  async function save(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/inventory/movements/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, product: Number(form.product), warehouse: Number(form.warehouse),
          movement_type: form.movement_type, date: form.date, quantity: form.quantity,
          unit_cost: form.unit_cost || null, reference: form.reference,
        }),
      })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />
  const totalValue = stock.reduce((s, r) => s + Number(r.quantity) * Number(r.average_cost), 0)

  return (
    <div>
      <PageHeader title="Inventario" subtitle="Existencias valoradas por costo promedio ponderado"
        actions={<CanWrite><Button onClick={startNew}><Plus size={16} /> Nuevo movimiento</Button></CanWrite>} />

      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Valor del inventario</p><p className="mt-1 text-xl font-bold">{money(totalValue)}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Productos con existencia</p><p className="mt-1 text-xl font-bold">{stock.filter((s) => Number(s.quantity) > 0).length}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Movimientos</p><p className="mt-1 text-xl font-bold">{movements.length}</p></Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-5">
        <Card className="xl:col-span-3">
          <div className="border-b border-slate-100 dark:border-slate-800 px-5 py-4"><h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">Movimientos recientes</h3></div>
          {movements.length === 0 ? <EmptyState title="Sin movimientos" description="Registre entradas y salidas de inventario." /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Fecha</th><th>Producto</th><th>Tipo</th><th className="text-right">Cantidad</th><th className="text-right">Costo unit.</th><th className="text-right">Total</th></tr></thead>
                <tbody>
                  {movements.slice(0, 20).map((m: any) => (
                    <tr key={m.id}>
                      <td className="text-slate-500 dark:text-slate-400">{date(m.date)}</td>
                      <td className="font-medium">{m.product_name}</td>
                      <td><Badge tone={['IN', 'ADJUST_IN'].includes(m.movement_type) ? 'green' : 'amber'}>{['IN', 'ADJUST_IN'].includes(m.movement_type) ? 'Entrada' : 'Salida'}</Badge></td>
                      <td className="text-right tabular-nums">{number(m.quantity, 2)}</td>
                      <td className="text-right tabular-nums">{money(m.unit_cost)}</td>
                      <td className="text-right font-semibold tabular-nums">{money(m.total_cost)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card className="xl:col-span-2">
          <div className="border-b border-slate-100 dark:border-slate-800 px-5 py-4"><h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">Existencias</h3></div>
          <div className="max-h-[28rem] divide-y divide-slate-100 dark:divide-slate-800 overflow-y-auto">
            {stock.map((s: any) => (
              <div key={s.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{s.product_name}</p>
                  <p className="text-xs text-slate-400">{s.product_code}</p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-semibold tabular-nums">{number(s.quantity, 2)}</p>
                  <p className="text-xs text-slate-400">{money(Number(s.quantity) * Number(s.average_cost))}</p>
                </div>
              </div>
            ))}
            {stock.length === 0 && <p className="px-5 py-8 text-sm text-slate-500 dark:text-slate-400">Sin existencias registradas.</p>}
          </div>
        </Card>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Nuevo movimiento de inventario">
        <form onSubmit={save} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Producto">
            <Select required value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value })}>
              <option value="">Seleccione…</option>
              {products.filter((p) => p.controls_inventory).map((p) => <option key={p.id} value={p.id}>{p.code} · {p.name}</option>)}
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Almacén">
              <Select required value={form.warehouse} onChange={(e) => setForm({ ...form, warehouse: e.target.value })}>
                <option value="">Seleccione…</option>
                {warehouses.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </Select>
            </Field>
            <Field label="Tipo">
              <Select value={form.movement_type} onChange={(e) => setForm({ ...form, movement_type: e.target.value })}>
                <option value="IN">Entrada</option><option value="OUT">Salida</option>
                <option value="ADJUST_IN">Ajuste positivo</option><option value="ADJUST_OUT">Ajuste negativo</option>
              </Select>
            </Field>
            <Field label="Fecha"><Input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></Field>
            <Field label="Cantidad"><Input type="number" step="0.01" min="0.01" required value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} /></Field>
            <Field label="Costo unitario" hint="Solo para entradas; en salidas se usa el costo promedio"><Input type="number" step="0.01" value={form.unit_cost} onChange={(e) => setForm({ ...form, unit_cost: e.target.value })} /></Field>
            <Field label="Referencia"><Input value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={saving}>Registrar movimiento</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
