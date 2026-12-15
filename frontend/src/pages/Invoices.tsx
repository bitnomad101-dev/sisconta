import { FormEvent, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Eye, CreditCard, FileText, AlertTriangle } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Badge, EmptyState, Modal, Alert } from '../components/ui'
import { money, date, statusLabel, today } from '../utils/format'
import type { Invoice, BankAccount } from '../types'

export default function Invoices({ type }: { type: 'SALE' | 'PURCHASE' }) {
  const companyId = useCompanyId()
  const isSale = type === 'SALE'
  const { data, loading, reload } = useApi<{ results: Invoice[] } | Invoice[]>(
    companyId ? `/billing/invoices/?company=${companyId}&type=${type}` : null, [companyId, type])
  const { data: banksData } = useApi<{ results: BankAccount[] } | BankAccount[]>(
    companyId ? `/banking/accounts/?company=${companyId}` : null, [companyId])
  const invoices = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const banks = useMemo(() => Array.isArray(banksData) ? banksData : banksData?.results ?? [], [banksData])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('ALL')
  const [selected, setSelected] = useState<Invoice | null>(null)
  const [payInvoice, setPayInvoice] = useState<Invoice | null>(null)
  const [payForm, setPayForm] = useState({ amount: '', exchange_rate: '1', method: 'TRANSFER', bank_account: '', reference: '' })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const filtered = invoices.filter((i) => {
    const matchQ = !q || i.number.toLowerCase().includes(q.toLowerCase()) || i.contact_name.toLowerCase().includes(q.toLowerCase())
    const matchS = status === 'ALL' || i.status === status
    return matchQ && matchS
  })
  // Los totales del encabezado se expresan en CUP; el detalle conserva la moneda original.
  const totalPending = filtered.reduce((s, i) => s + Number(i.balance) * Number(i.exchange_rate), 0)
  const totalAll = filtered.reduce((s, i) => s + Number(i.total) * Number(i.exchange_rate), 0)

  function openPay(inv: Invoice) {
    const matching = banks.filter((b) => b.currency === inv.currency)
    setPayInvoice(inv)
    setPayForm({
      amount: inv.balance, exchange_rate: inv.exchange_rate, method: 'TRANSFER',
      bank_account: matching[0] ? String(matching[0].id) : '', reference: '',
    })
    setError('')
  }

  async function doPay(e: FormEvent) {
    e.preventDefault()
    if (!payInvoice) return
    setSaving(true); setError('')
    try {
      await api('/billing/payments/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, invoice: payInvoice.id,
          payment_type: isSale ? 'RECEIPT' : 'PAYMENT', date: today(),
          amount: payForm.amount, currency: payInvoice.currency,
          exchange_rate: payForm.exchange_rate, method: payForm.method,
          bank_account: payForm.bank_account ? Number(payForm.bank_account) : null,
          reference: payForm.reference,
        }),
      })
      setPayInvoice(null); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  const base = isSale ? '/facturacion/ventas' : '/facturacion/compras'

  return (
    <div>
      <PageHeader title={isSale ? 'Facturas de venta' : 'Facturas de compra'}
        subtitle={isSale ? 'Ingresos, cuentas por cobrar y cobros' : 'Compras, cuentas por pagar y pagos'}
        actions={<Link to={`${base}/nueva`}><Button><Plus size={16} /> Nueva {isSale ? 'venta' : 'compra'}</Button></Link>} />

      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Total facturado (CUP)</p><p className="mt-1 text-xl font-bold">{money(totalAll)}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Pendiente de {isSale ? 'cobro' : 'pago'} (CUP)</p><p className="mt-1 text-xl font-bold text-amber-600">{money(totalPending)}</p></Card>
        <Card className="p-4"><p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Facturas</p><p className="mt-1 text-xl font-bold">{filtered.length}</p></Card>
      </div>

      <Card>
        <div className="flex flex-col gap-3 border-b border-slate-100 dark:border-slate-800 p-4 sm:flex-row sm:items-center">
          <div className="relative max-w-sm flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input placeholder="Buscar factura o tercero…" className="pl-9" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <Select className="sm:w-48" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="ALL">Todos los estados</option>
            <option value="ISSUED">Emitidas</option><option value="PARTIAL">Parciales</option>
            <option value="PAID">Pagadas</option><option value="DRAFT">Borradores</option>
          </Select>
        </div>
        {filtered.length === 0 ? <EmptyState title={`Sin facturas de ${isSale ? 'venta' : 'compra'}`} description="Registre su primera factura para comenzar." action={<Link to={`${base}/nueva`}><Button><Plus size={16} /> Nueva factura</Button></Link>} /> : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Número</th><th>Tercero</th><th>Fecha</th><th>Vencimiento</th><th>Estado</th><th className="text-right">Total</th><th className="text-right">Saldo</th><th></th></tr></thead>
              <tbody>
                {filtered.map((inv) => (
                  <tr key={inv.id}>
                    <td className="font-semibold text-slate-900 dark:text-slate-100">{inv.number}</td>
                    <td>{inv.contact_name}</td>
                    <td className="text-slate-500 dark:text-slate-400">{date(inv.date)}</td>
                    <td className={inv.is_overdue ? 'text-rose-600 font-medium' : 'text-slate-500 dark:text-slate-400'}>{date(inv.due_date)}</td>
                    <td><Badge tone={inv.status === 'PAID' ? 'green' : inv.status === 'PARTIAL' ? 'amber' : inv.is_overdue ? 'red' : 'blue'}>{statusLabel[inv.status] ?? inv.status}</Badge></td>
                    <td className="text-right tabular-nums">{money(inv.total, inv.currency_code)}</td>
                    <td className={`text-right tabular-nums font-semibold ${Number(inv.balance) > 0 ? 'text-amber-600' : 'text-slate-400'}`}>{money(inv.balance, inv.currency_code)}</td>
                    <td>
                      <div className="flex justify-end gap-1">
                        <button onClick={() => setSelected(inv)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200" title="Ver detalle"><Eye size={16} /></button>
                        {Number(inv.balance) > 0 && inv.status !== 'VOID' && (
                          <button onClick={() => openPay(inv)} className="rounded-lg p-1.5 text-slate-400 hover:bg-emerald-50 hover:text-emerald-600" title={isSale ? 'Registrar cobro' : 'Registrar pago'}><CreditCard size={16} /></button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Factura ${selected?.number ?? ''}`} wide>
        {selected && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 dark:bg-slate-950 p-4 text-sm sm:grid-cols-4">
              <div><p className="text-xs text-slate-400">Tercero</p><p className="font-semibold">{selected.contact_name}</p></div>
              <div><p className="text-xs text-slate-400">Fecha</p><p className="font-semibold">{date(selected.date)}</p></div>
              <div><p className="text-xs text-slate-400">Moneda</p><p className="font-semibold">{selected.currency_code}</p></div>
              <div><p className="text-xs text-slate-400">Estado</p><Badge tone={selected.status === 'PAID' ? 'green' : 'amber'}>{statusLabel[selected.status]}</Badge></div>
            </div>
            <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700">
              <table className="table-base">
                <thead><tr><th>Descripción</th><th className="text-right">Cant.</th><th className="text-right">Precio</th><th className="text-right">Desc.</th><th className="text-right">Impuesto</th><th className="text-right">Total</th></tr></thead>
                <tbody>
                  {selected.lines.map((l, idx) => (
                    <tr key={idx}>
                      <td>{l.description}</td><td className="text-right">{Number(l.quantity)}</td>
                      <td className="text-right">{money(l.unit_price)}</td><td className="text-right">{Number(l.discount_pct)}%</td>
                      <td className="text-right">{money(l.tax_amount)}</td><td className="text-right font-semibold">{money(l.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="ml-auto max-w-xs space-y-1.5 text-sm">
              <div className="flex justify-between"><span className="text-slate-500 dark:text-slate-400">Subtotal</span><span>{money(selected.subtotal, selected.currency_code)}</span></div>
              <div className="flex justify-between"><span className="text-slate-500 dark:text-slate-400">Impuestos</span><span>{money(selected.tax_total, selected.currency_code)}</span></div>
              <div className="flex justify-between border-t pt-1.5 font-bold"><span>Total</span><span>{money(selected.total, selected.currency_code)}</span></div>
              <div className="flex justify-between text-emerald-600"><span>Pagado</span><span>{money(selected.amount_paid, selected.currency_code)}</span></div>
              <div className="flex justify-between text-amber-600 font-semibold"><span>Saldo</span><span>{money(selected.balance, selected.currency_code)}</span></div>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={!!payInvoice} onClose={() => setPayInvoice(null)} title={isSale ? 'Registrar cobro' : 'Registrar pago'}>
        {payInvoice && (
          <form onSubmit={doPay} className="space-y-4">
            {error && <Alert>{error}</Alert>}
            <div className="rounded-xl bg-slate-50 dark:bg-slate-950 p-4 text-sm">
              <div className="flex justify-between"><span className="text-slate-500 dark:text-slate-400">Factura</span><span className="font-semibold">{payInvoice.number}</span></div>
              <div className="mt-1 flex justify-between"><span className="text-slate-500 dark:text-slate-400">Saldo pendiente</span><span className="font-semibold text-amber-600">{money(payInvoice.balance, payInvoice.currency_code)}</span></div>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Field label="Importe"><Input type="number" step="0.01" min="0.01" max={payInvoice.balance} value={payForm.amount} onChange={(e) => setPayForm({ ...payForm, amount: e.target.value })} required /></Field>
              <Field label="Tasa de cambio (CUP por unidad)"><Input type="number" step="0.000001" min="0.000001" value={payForm.exchange_rate} onChange={(e) => setPayForm({ ...payForm, exchange_rate: e.target.value })} required /></Field>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Forma de pago">
                <Select value={payForm.method} onChange={(e) => setPayForm({ ...payForm, method: e.target.value })}>
                  <option value="TRANSFER">Transferencia</option><option value="CASH">Efectivo</option>
                  <option value="CHECK">Cheque</option><option value="CARD">Tarjeta</option>
                </Select>
              </Field>
              <Field label="Cuenta bancaria">
                <Select value={payForm.bank_account} onChange={(e) => setPayForm({ ...payForm, bank_account: e.target.value })}>
                  <option value="">Caja / efectivo</option>
                  {banks.filter((b) => b.currency === payInvoice.currency).map((b) => (
                    <option key={b.id} value={b.id}>{b.name} ({b.currency_code})</option>
                  ))}
                </Select>
              </Field>
            </div>
            <Field label="Referencia"><Input value={payForm.reference} onChange={(e) => setPayForm({ ...payForm, reference: e.target.value })} placeholder="Nro. transferencia, cheque…" /></Field>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setPayInvoice(null)}>Cancelar</Button>
              <Button type="submit" loading={saving}>{isSale ? 'Registrar cobro' : 'Registrar pago'}</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
