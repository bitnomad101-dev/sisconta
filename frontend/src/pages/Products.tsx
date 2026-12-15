import { FormEvent, useMemo, useState } from 'react'
import { Plus, Search, Pencil, Package, AlertTriangle } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert } from '../components/ui'
import { money, number } from '../utils/format'
import type { Account, Product, Tax } from '../types'

const blank = {
  code: '', name: '', description: '', product_type: 'GOOD', unit: 'U', sale_price: '0', purchase_price: '0',
  inventory_account: '', purchase_account: '', income_account: '', cost_account: '', default_tax: '', controls_inventory: true, min_stock: '0', active: true,
}

export default function Products() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: Product[] } | Product[]>(companyId ? `/inventory/products/?company=${companyId}` : null, [companyId])
  const { data: accData } = useApi<{ results: Account[] } | Account[]>(companyId ? `/accounting/accounts/?company=${companyId}` : null, [companyId])
  const { data: taxData } = useApi<{ results: Tax[] } | Tax[]>(companyId ? `/taxes/taxes/?company=${companyId}` : null, [companyId])
  const products = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const accounts = useMemo(() => (Array.isArray(accData) ? accData : accData?.results ?? []).filter((a) => a.postable), [accData])
  const taxes = useMemo(() => Array.isArray(taxData) ? taxData : taxData?.results ?? [], [taxData])
  const [q, setQ] = useState('')
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Product | null>(null)
  const [form, setForm] = useState<any>(blank)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const filtered = products.filter((p) => !q || p.code.toLowerCase().includes(q.toLowerCase()) || p.name.toLowerCase().includes(q.toLowerCase()))
  const lowStock = products.filter((p) => p.controls_inventory && Number(p.stock_quantity ?? 0) <= Number(p.min_stock) && Number(p.min_stock) > 0)
  const inventoryValue = products.reduce((s, p) => s + Number(p.stock_quantity ?? 0) * Number(p.cost ?? 0), 0)

  function startNew() { setEditing(null); setForm(blank); setError(''); setOpen(true) }
  function startEdit(p: Product) {
    setEditing(p)
    setForm({ ...p, inventory_account: p.inventory_account ?? '', purchase_account: p.purchase_account ?? '', income_account: p.income_account ?? '', cost_account: p.cost_account ?? '', default_tax: p.default_tax ?? '' })
    setError(''); setOpen(true)
  }

  async function save(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      const payload = {
        ...form, company: companyId,
        inventory_account: form.inventory_account ? Number(form.inventory_account) : null,
        purchase_account: form.purchase_account ? Number(form.purchase_account) : null,
        income_account: form.income_account ? Number(form.income_account) : null,
        cost_account: form.cost_account ? Number(form.cost_account) : null,
        default_tax: form.default_tax ? Number(form.default_tax) : null,
      }
      if (editing) await api(`/inventory/products/${editing.id}/`, { method: 'PATCH', body: JSON.stringify(payload) })
      else await api('/inventory/products/', { method: 'POST', body: JSON.stringify(payload) })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Productos y servicios" subtitle="Catálogo, precios, impuestos y control de existencias"
        actions={<CanWrite><Button onClick={startNew}><Plus size={16} /> Nuevo producto</Button></CanWrite>} />
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Productos</p><p className="mt-1 text-xl font-bold">{products.length}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Valor inventario</p><p className="mt-1 text-xl font-bold">{money(inventoryValue)}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Bajo stock</p><p className={`mt-1 text-xl font-bold ${lowStock.length ? 'text-amber-600' : ''}`}>{lowStock.length}</p></Card>
      </div>
      <Card>
        <div className="border-b border-slate-100 dark:border-slate-800 p-4">
          <div className="relative max-w-sm">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input placeholder="Buscar producto…" className="pl-9" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
        {filtered.length === 0 ? <EmptyState title="Sin productos" description="Cree su catálogo de bienes y servicios." action={<Button onClick={startNew}><Plus size={16} /> Nuevo producto</Button>} /> : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Producto</th><th>Tipo</th><th className="text-right">Venta</th><th className="text-right">Compra</th><th className="text-right">Existencia</th><th className="text-right">Costo prom.</th><th>Impuesto</th><th></th></tr></thead>
              <tbody>
                {filtered.map((p) => {
                  const low = p.controls_inventory && Number(p.stock_quantity ?? 0) <= Number(p.min_stock) && Number(p.min_stock) > 0
                  return (
                    <tr key={p.id}>
                      <td>
                        <div className="flex items-center gap-3">
                          <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${low ? 'bg-amber-100 text-amber-600' : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400'}`}><Package size={16} /></div>
                          <div><p className="font-semibold text-slate-900 dark:text-slate-100">{p.name}</p><p className="text-xs text-slate-400">{p.code}</p></div>
                        </div>
                      </td>
                      <td><Badge tone={p.product_type === 'GOOD' ? 'blue' : 'violet'}>{p.product_type === 'GOOD' ? 'Bien' : 'Servicio'}</Badge></td>
                      <td className="text-right tabular-nums">{money(p.sale_price)}</td>
                      <td className="text-right tabular-nums">{money(p.purchase_price)}</td>
                      <td className="text-right tabular-nums">
                        {p.controls_inventory ? <span className={low ? 'font-semibold text-amber-600' : ''}>{number(p.stock_quantity ?? 0, 2)} {low && <AlertTriangle size={12} className="inline" />}</span> : <span className="text-slate-400">—</span>}
                      </td>
                      <td className="text-right tabular-nums">{money(p.cost)}</td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">{taxes.find((t) => t.id === p.default_tax)?.rate ?? '—'}%</td>
                      <td><button onClick={() => startEdit(p)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200"><Pencil size={16} /></button></td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title={editing ? 'Editar producto' : 'Nuevo producto'} wide>
        <form onSubmit={save} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Código"><Input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} /></Field>
            <Field label="Nombre"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Tipo">
              <Select value={form.product_type} onChange={(e) => setForm({ ...form, product_type: e.target.value })}>
                <option value="GOOD">Bien</option><option value="SERVICE">Servicio</option>
              </Select>
            </Field>
            <Field label="Unidad"><Input value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} /></Field>
            <Field label="Precio de venta"><Input type="number" step="0.01" value={form.sale_price} onChange={(e) => setForm({ ...form, sale_price: e.target.value })} /></Field>
            <Field label="Precio de compra"><Input type="number" step="0.01" value={form.purchase_price} onChange={(e) => setForm({ ...form, purchase_price: e.target.value })} /></Field>
            <Field label="Impuesto por defecto">
              <Select value={form.default_tax} onChange={(e) => setForm({ ...form, default_tax: e.target.value })}>
                <option value="">Sin impuesto</option>
                {taxes.map((t) => <option key={t.id} value={t.id}>{t.code} · {t.rate}%</option>)}
              </Select>
            </Field>
            <Field label="Stock mínimo"><Input type="number" step="0.01" value={form.min_stock} onChange={(e) => setForm({ ...form, min_stock: e.target.value })} /></Field>
            <Field label="Cuenta de inventario">
              <Select value={form.inventory_account} onChange={(e) => setForm({ ...form, inventory_account: e.target.value })}>
                <option value="">Automática (189)</option>
                {accounts.filter((a) => a.account_type === 'ASSET').map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
              </Select>
            </Field>
            <Field label="Cuenta de compras/gastos">
              <Select value={form.purchase_account} onChange={(e) => setForm({ ...form, purchase_account: e.target.value })}>
                <option value="">Automática (860)</option>
                {accounts.filter((a) => a.account_type === 'EXPENSE' || a.account_type === 'COST').map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
              </Select>
            </Field>
            <Field label="Cuenta de ingresos">
              <Select value={form.income_account} onChange={(e) => setForm({ ...form, income_account: e.target.value })}>
                <option value="">Automática (900)</option>
                {accounts.filter((a) => a.account_type === 'INCOME').map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
              </Select>
            </Field>
            <Field label="Cuenta de costo">
              <Select value={form.cost_account} onChange={(e) => setForm({ ...form, cost_account: e.target.value })}>
                <option value="">Automática (814)</option>
                {accounts.filter((a) => a.account_type === 'COST').map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
              </Select>
            </Field>
            <Field label="Descripción" className="sm:col-span-2"><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          </div>
          <div className="flex flex-wrap gap-4">
            <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200"><input type="checkbox" checked={form.controls_inventory} onChange={(e) => setForm({ ...form, controls_inventory: e.target.checked })} className="rounded border-slate-300" /> Controla inventario</label>
            <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200"><input type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} className="rounded border-slate-300" /> Activo</label>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={saving}>{editing ? 'Guardar cambios' : 'Crear producto'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
