import { FormEvent, useMemo, useState } from 'react'
import { Plus, Bitcoin, TrendingUp, ArrowLeftRight } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, StatCard, Tabs } from '../components/ui'
import { money, number, date, today } from '../utils/format'
import type { CryptoWallet, CryptoTransaction } from '../types'

export default function Crypto() {
  const companyId = useCompanyId()
  const [tab, setTab] = useState('wallets')
  const { data, loading, reload } = useApi<{ results: CryptoWallet[] } | CryptoWallet[]>(companyId ? `/crypto/wallets/?company=${companyId}` : null, [companyId])
  const { data: txData, reload: reloadTx } = useApi<{ results: CryptoTransaction[] } | CryptoTransaction[]>(companyId ? `/crypto/transactions/?company=${companyId}` : null, [companyId])
  const { data: curData } = useApi<{ results: any[] } | any[]>('/currencies/')
  const { data: accData } = useApi<{ results: any[] } | any[]>(companyId ? `/accounting/accounts/?company=${companyId}` : null, [companyId])
  const wallets = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const txs = useMemo(() => Array.isArray(txData) ? txData : txData?.results ?? [], [txData])
  const currencies = useMemo(() => (Array.isArray(curData) ? curData : curData?.results ?? []).filter((c: any) => c.is_crypto), [curData])
  const accounts = useMemo(() => Array.isArray(accData) ? accData : accData?.results ?? [], [accData])
  const [open, setOpen] = useState(false)
  const [txOpen, setTxOpen] = useState(false)
  const [txType, setTxType] = useState<'BUY' | 'SELL'>('BUY')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ name: '', currency: '', address: '', account: '' })
  const [txForm, setTxForm] = useState({ wallet: '', date: today(), quantity: '', unit_price: '', fee: '0', reference: '' })

  const totalValue = wallets.reduce((s, w) => s + Number(w.book_value), 0)

  async function createWallet(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/crypto/wallets/', { method: 'POST', body: JSON.stringify({ ...form, company: companyId, currency: Number(form.currency), account: form.account ? Number(form.account) : null }) })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  function openTx(type: 'BUY' | 'SELL', wallet?: CryptoWallet) {
    setTxType(type)
    setTxForm({ wallet: wallet ? String(wallet.id) : (wallets[0] ? String(wallets[0].id) : ''), date: today(), quantity: '', unit_price: '', fee: '0', reference: '' })
    setError(''); setTxOpen(true)
  }

  async function createTx(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/crypto/transactions/', { method: 'POST', body: JSON.stringify({ company: companyId, transaction_type: txType, wallet: Number(txForm.wallet), date: txForm.date, quantity: txForm.quantity, unit_price: txForm.unit_price, fee: txForm.fee || 0, reference: txForm.reference }) })
      setTxOpen(false); reload(); reloadTx()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Criptoactivos" subtitle="Activos virtuales NEC 18 · Resolución 268/2023 del BCC"
        actions={<>
          <Button variant="secondary" onClick={() => openTx('SELL')}><ArrowLeftRight size={16} /> Vender</Button>
          <Button onClick={() => openTx('BUY')}><Plus size={16} /> Comprar</Button>
        </>} />
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <StatCard label="Valor en libros" value={money(totalValue)} icon={<Bitcoin size={20} />} tone="violet" />
        <StatCard label="Billeteras" value={String(wallets.length)} icon={<Bitcoin size={20} />} tone="amber" />
        <StatCard label="Transacciones" value={String(txs.length)} icon={<TrendingUp size={20} />} tone="blue" />
      </div>
      <div className="mb-4"><Tabs value={tab} onChange={setTab} tabs={[{ id: 'wallets', label: 'Billeteras', count: wallets.length }, { id: 'tx', label: 'Transacciones', count: txs.length }]} /></div>

      {tab === 'wallets' ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {wallets.map((w) => (
            <Card key={w.id} className="p-5">
              <div className="flex items-center justify-between"><Badge tone="violet">{w.currency_code}</Badge><span className="text-xs text-slate-400">{w.address ? w.address.slice(0, 12) + '…' : 'Sin dirección'}</span></div>
              <p className="mt-3 text-lg font-bold">{w.name}</p>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div><p className="text-xs text-slate-400">Cantidad</p><p className="font-semibold tabular-nums">{number(w.quantity, 8)}</p></div>
                <div><p className="text-xs text-slate-400">Costo promedio</p><p className="font-semibold tabular-nums">{money(w.average_cost)}</p></div>
              </div>
              <p className="mt-3 border-t border-slate-100 dark:border-slate-800 pt-3 text-xl font-bold text-brand-700">{money(w.book_value)}</p>
              <div className="mt-3 flex gap-2"><Button variant="secondary" className="flex-1" onClick={() => openTx('BUY', w)}>Comprar</Button><Button variant="secondary" className="flex-1" onClick={() => openTx('SELL', w)}>Vender</Button></div>
            </Card>
          ))}
          <button onClick={() => { setOpen(true); setError('') }} className="flex min-h-[220px] flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-slate-200 dark:border-slate-700 text-sm font-medium text-slate-400 transition hover:border-brand-300 hover:text-brand-600">
            <Plus size={22} /> Nueva billetera
          </button>
        </div>
      ) : (
        <Card>
          {txs.length === 0 ? <EmptyState title="Sin transacciones" description="Registre compras, ventas y revaluaciones." /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Fecha</th><th>Billetera</th><th>Tipo</th><th className="text-right">Cantidad</th><th className="text-right">Precio</th><th className="text-right">Total CUP</th><th>Referencia</th></tr></thead>
                <tbody>
                  {txs.map((t) => (
                    <tr key={t.id}><td className="text-slate-500 dark:text-slate-400">{date(t.date)}</td><td>{t.wallet_name} <span className="text-xs text-slate-400">{t.currency_code}</span></td><td><Badge tone={t.transaction_type === 'BUY' || t.transaction_type === 'RECEIVE' ? 'green' : t.transaction_type === 'SELL' ? 'amber' : 'violet'}>{t.transaction_type}</Badge></td><td className="text-right tabular-nums">{number(t.quantity, 8)}</td><td className="text-right tabular-nums">{money(t.unit_price)}</td><td className="text-right font-semibold tabular-nums">{money(t.total_cup)}</td><td className="text-slate-500 dark:text-slate-400">{t.reference || '—'}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Nueva billetera cripto">
        <form onSubmit={createWallet} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Nombre"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Criptoactivo"><Select required value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value })}><option value="">Seleccione…</option>{currencies.map((c: any) => <option key={c.id} value={c.id}>{c.code}</option>)}</Select></Field>
            <Field label="Cuenta contable"><Select value={form.account} onChange={(e) => setForm({ ...form, account: e.target.value })}><option value="">255.01</option>{accounts.filter((a: any) => a.postable && a.code.startsWith('255')).map((a: any) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}</Select></Field>
            <Field label="Dirección / ID" className="col-span-2"><Input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Crear billetera</Button></div>
        </form>
      </Modal>

      <Modal open={txOpen} onClose={() => setTxOpen(false)} title={txType === 'BUY' ? 'Comprar criptoactivo' : 'Vender criptoactivo'}>
        <form onSubmit={createTx} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Billetera"><Select required value={txForm.wallet} onChange={(e) => setTxForm({ ...txForm, wallet: e.target.value })}><option value="">Seleccione…</option>{wallets.map((w) => <option key={w.id} value={w.id}>{w.name} · {w.currency_code}</option>)}</Select></Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Fecha"><Input type="date" value={txForm.date} onChange={(e) => setTxForm({ ...txForm, date: e.target.value })} /></Field>
            <Field label="Cantidad"><Input type="number" step="0.00000001" required value={txForm.quantity} onChange={(e) => setTxForm({ ...txForm, quantity: e.target.value })} /></Field>
            <Field label="Precio unitario (CUP)"><Input type="number" step="0.01" required value={txForm.unit_price} onChange={(e) => setTxForm({ ...txForm, unit_price: e.target.value })} /></Field>
            <Field label="Comisión (CUP)"><Input type="number" step="0.01" value={txForm.fee} onChange={(e) => setTxForm({ ...txForm, fee: e.target.value })} /></Field>
            <Field label="Referencia" className="col-span-2"><Input value={txForm.reference} onChange={(e) => setTxForm({ ...txForm, reference: e.target.value })} /></Field>
          </div>
          <p className="rounded-xl bg-slate-50 dark:bg-slate-950 p-3 text-xs text-slate-500 dark:text-slate-400">El asiento se genera automáticamente contra la cuenta 255.01 y la cuenta de banco/caja. Las diferencias se registran en 924/839.</p>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setTxOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>{txType === 'BUY' ? 'Registrar compra' : 'Registrar venta'}</Button></div>
        </form>
      </Modal>
    </div>
  )
}
