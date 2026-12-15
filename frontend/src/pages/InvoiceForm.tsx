import { FormEvent, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Plus, Trash2, ArrowLeft, Save } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Alert, Badge } from '../components/ui'
import { money, today } from '../utils/format'
import type { Contact, Product, Tax, Company } from '../types'

interface Line { product: string; description: string; quantity: string; unit_price: string; discount_pct: string; tax: string }
const emptyLine = (): Line => ({ product: '', description: '', quantity: '1', unit_price: '', discount_pct: '0', tax: '' })

function moneyNum(v: any) { return Number(v || 0) }

export default function InvoiceForm({ type }: { type: 'SALE' | 'PURCHASE' }) {
  const companyId = useCompanyId()
  const navigate = useNavigate()
  const isSale = type === 'SALE'
  const todayStr = today()
  const [contact, setContact] = useState('')
  const [date, setDate] = useState(todayStr)
  const [dueDate, setDueDate] = useState('')
  const [currency, setCurrency] = useState('')
  const [exchangeRate, setExchangeRate] = useState('1')
  const [warehouse, setWarehouse] = useState('')
  const [notes, setNotes] = useState('')
  const [priceIncludesTax, setPriceIncludesTax] = useState(false)
  const [lines, setLines] = useState<Line[]>([emptyLine()])
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const { data: conData, loading: loadingContacts } = useApi<{ results: Contact[] } | Contact[]>(companyId ? `/contacts/?company=${companyId}` : null, [companyId])
  const { data: prodData } = useApi<{ results: Product[] } | Product[]>(companyId ? `/inventory/products/?company=${companyId}` : null, [companyId])
  const { data: taxData } = useApi<{ results: Tax[] } | Tax[]>(companyId ? `/taxes/taxes/?company=${companyId}` : null, [companyId])
  const { data: whData } = useApi<{ results: any[] } | any[]>(companyId ? `/inventory/warehouses/?company=${companyId}` : null, [companyId])
  const { data: curData } = useApi<{ results: any[] } | any[]>(`/currencies/`, [])
  const { data: compData } = useApi<{ results: Company[] } | Company[]>('/companies/', [])

  const contacts = useMemo(() => (Array.isArray(conData) ? conData : conData?.results ?? []).filter((c) => isSale ? ['CUSTOMER', 'BOTH'].includes(c.contact_type) : ['SUPPLIER', 'BOTH'].includes(c.contact_type)), [conData, isSale])
  const products = useMemo(() => Array.isArray(prodData) ? prodData : prodData?.results ?? [], [prodData])
  const taxes = useMemo(() => Array.isArray(taxData) ? taxData : taxData?.results ?? [], [taxData])
  const warehouses = useMemo(() => Array.isArray(whData) ? whData : whData?.results ?? [], [whData])
  const currencies = useMemo(() => Array.isArray(curData) ? curData : curData?.results ?? [], [curData])
  const company = useMemo(() => {
    const list = Array.isArray(compData) ? compData : compData?.results ?? []
    return list.find((c) => c.id === companyId)
  }, [compData, companyId])
  const currencyCode = currencies.find((c: any) => String(c.id) === currency)?.code ?? 'CUP'

  // Inicializar moneda y almacén
  useEffect(() => {
    if (!currency && currencies.length) {
      const cup = currencies.find((c: any) => c.code === 'CUP') ?? currencies[0]
      setCurrency(String(cup.id))
    }
    if (!warehouse && warehouses.length) setWarehouse(String(warehouses[0].id))
  }, [currencies, warehouses, currency, warehouse])

  // La moneda funcional CUP siempre se registra con tasa 1.
  useEffect(() => {
    if (currencyCode === 'CUP') setExchangeRate('1')
  }, [currencyCode])

  const computed = lines.map((l) => {
    const qty = moneyNum(l.quantity), price = moneyNum(l.unit_price), disc = moneyNum(l.discount_pct)
    const gross = qty * price * (1 - disc / 100)
    const tax = taxes.find((t) => String(t.id) === l.tax)
    const rate = tax ? Number(tax.rate) : 0
    let base = gross
    let taxAmount = 0
    if (priceIncludesTax && rate) { base = gross / (1 + rate / 100); taxAmount = gross - base }
    else taxAmount = gross * rate / 100
    return { base, taxAmount, total: base + taxAmount }
  })
  const subtotal = computed.reduce((s, c) => s + c.base, 0)
  const taxTotal = computed.reduce((s, c) => s + c.taxAmount, 0)
  const total = subtotal + taxTotal

  function update(i: number, key: keyof Line, value: string) {
    setLines((prev) => prev.map((l, idx) => {
      if (idx !== i) return l
      const next = { ...l, [key]: value }
      if (key === 'product') {
        const p = products.find((x) => String(x.id) === value)
        if (p) {
          next.description = p.name
          next.unit_price = isSale ? p.sale_price : p.purchase_price
          if (p.default_tax) next.tax = String(p.default_tax)
        }
      }
      return next
    }))
  }

  async function submit(e: FormEvent) {
    e.preventDefault(); setError('')
    if (!contact) { setError('Seleccione un tercero.'); return }
    if (!currency) { setError('Seleccione una moneda.'); return }
    if (lines.some((l) => !l.description && !l.product)) { setError('Complete la descripción de todas las líneas.'); return }
    setSaving(true)
    try {
      await api('/billing/invoices/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, invoice_type: type, contact: Number(contact), date, due_date: dueDate || null,
          currency: Number(currency), exchange_rate: exchangeRate || '1', warehouse: warehouse ? Number(warehouse) : null,
          notes, price_includes_tax: priceIncludesTax,
          lines: lines.map((l) => ({
            product: l.product ? Number(l.product) : null, description: l.description,
            quantity: l.quantity || '0', unit_price: l.unit_price || '0',
            discount_pct: l.discount_pct || '0', tax: l.tax ? Number(l.tax) : null,
          })),
        }),
      })
      navigate(isSale ? '/facturacion/ventas' : '/facturacion/compras')
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loadingContacts) return <Spinner />
  const base = isSale ? '/facturacion/ventas' : '/facturacion/compras'

  return (
    <div>
      <PageHeader title={`Nueva ${isSale ? 'factura de venta' : 'factura de compra'}`}
        subtitle={isSale ? 'Genere ingresos, impuestos y cuentas por cobrar' : 'Registre compras, inventario y cuentas por pagar'}
        actions={<Link to={base}><Button variant="secondary"><ArrowLeft size={16} /> Volver</Button></Link>} />
      <form onSubmit={submit} className="space-y-5">
        {error && <Alert>{error}</Alert>}
        <Card className="p-5">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Field label={isSale ? 'Cliente' : 'Proveedor'} className="lg:col-span-2">
              <Select value={contact} onChange={(e) => setContact(e.target.value)} required>
                <option value="">Seleccione…</option>
                {contacts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </Select>
            </Field>
            <Field label="Fecha"><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} required /></Field>
            <Field label="Vencimiento"><Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} /></Field>
            <Field label="Moneda">
              <Select value={currency} onChange={(e) => setCurrency(e.target.value)}>
                {currencies.map((c: any) => <option key={c.id} value={c.id}>{c.code}</option>)}
              </Select>
            </Field>
            <Field label="Tasa de cambio" hint={currencyCode === 'CUP' ? 'CUP = 1' : 'CUP por 1 unidad'}>
              <Input type="number" step="0.000001" value={exchangeRate} onChange={(e) => setExchangeRate(e.target.value)} disabled={currencyCode === 'CUP'} />
            </Field>
            <Field label="Almacén">
              <Select value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
                <option value="">Sin inventario</option>
                {warehouses.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </Select>
            </Field>
            <Field label="Referencia / notas"><Input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Opcional" /></Field>
          </div>
          <label className="mt-4 flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input type="checkbox" checked={priceIncludesTax} onChange={(e) => setPriceIncludesTax(e.target.checked)} className="rounded border-slate-300" />
            Los precios incluyen impuestos
          </label>
        </Card>

        <Card>
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 px-5 py-3">
            <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">Líneas de la factura</h3>
            <Button type="button" variant="secondary" onClick={() => setLines([...lines, emptyLine()])}><Plus size={15} /> Añadir línea</Button>
          </div>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th className="min-w-[190px]">Producto / servicio</th><th className="min-w-[180px]">Descripción</th><th className="w-24">Cant.</th><th className="w-32">Precio</th><th className="w-24">Desc. %</th><th className="w-40">Impuesto</th><th className="w-28 text-right">Total</th><th></th></tr></thead>
              <tbody>
                {lines.map((l, i) => (
                  <tr key={i}>
                    <td>
                      <Select value={l.product} onChange={(e) => update(i, 'product', e.target.value)}>
                        <option value="">— Libre —</option>
                        {products.map((p) => <option key={p.id} value={p.id}>{p.code} · {p.name}</option>)}
                      </Select>
                    </td>
                    <td><Input value={l.description} onChange={(e) => update(i, 'description', e.target.value)} placeholder="Descripción" /></td>
                    <td><Input type="number" step="0.01" min="0.01" className="text-right" value={l.quantity} onChange={(e) => update(i, 'quantity', e.target.value)} /></td>
                    <td><Input type="number" step="0.01" min="0" className="text-right" value={l.unit_price} onChange={(e) => update(i, 'unit_price', e.target.value)} /></td>
                    <td><Input type="number" step="0.01" min="0" max="100" className="text-right" value={l.discount_pct} onChange={(e) => update(i, 'discount_pct', e.target.value)} /></td>
                    <td>
                      <Select value={l.tax} onChange={(e) => update(i, 'tax', e.target.value)}>
                        <option value="">Sin impuesto</option>
                        {taxes.map((t) => <option key={t.id} value={t.id}>{t.code} · {t.rate}%</option>)}
                      </Select>
                    </td>
                    <td className="text-right font-semibold tabular-nums">{money(computed[i]?.total ?? 0, currencyCode)}</td>
                    <td><button type="button" onClick={() => setLines(lines.filter((_, idx) => idx !== i))} className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600" disabled={lines.length === 1}><Trash2 size={16} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <div className="flex flex-col items-end gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="text-sm text-slate-500 dark:text-slate-400">
            {company && <Badge tone="green">Régimen {company.fiscal_regime ?? 'MIPYME'}</Badge>}
            <p className="mt-2 max-w-md">Los impuestos se calculan según la configuración vigente y se registran automáticamente en el asiento contable.</p>
          </div>
          <Card className="w-full max-w-sm p-5">
            <div className="space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-slate-500 dark:text-slate-400">Subtotal</span><span className="tabular-nums">{money(subtotal, currencyCode)}</span></div>
              <div className="flex justify-between"><span className="text-slate-500 dark:text-slate-400">Impuestos</span><span className="tabular-nums">{money(taxTotal, currencyCode)}</span></div>
              <div className="flex justify-between border-t border-slate-200 dark:border-slate-700 pt-2 text-base font-bold"><span>Total</span><span className="tabular-nums">{money(total, currencyCode)}</span></div>
            </div>
            <div className="mt-4 flex gap-2">
              <Link to={base} className="flex-1"><Button type="button" variant="secondary" className="w-full">Cancelar</Button></Link>
              <Button type="submit" loading={saving} className="flex-1"><Save size={16} /> Emitir</Button>
            </div>
          </Card>
        </div>
      </form>
    </div>
  )
}
