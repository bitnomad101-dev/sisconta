import { FormEvent, useMemo, useState } from 'react'
import { Plus, Wallet, ArrowDownLeft, ArrowUpRight, CheckCircle2 } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, Tabs, StatCard } from '../components/ui'
import { money, date, today } from '../utils/format'
import type { Account, BankAccount, BankTransaction } from '../types'

export default function Banking() {
  const companyId = useCompanyId()
  const [tab, setTab] = useState('accounts')
  const { data, loading, reload } = useApi<{ results: BankAccount[] } | BankAccount[]>(companyId ? `/banking/accounts/?company=${companyId}` : null, [companyId])
  const { data: txData, reload: reloadTx } = useApi<{ results: BankTransaction[] } | BankTransaction[]>(companyId ? `/banking/transactions/?company=${companyId}` : null, [companyId])
  const { data: accData } = useApi<{ results: Account[] } | Account[]>(companyId ? `/accounting/accounts/?company=${companyId}` : null, [companyId])
  const { data: curData } = useApi<{ results: any[] } | any[]>('/currencies/')
  const { data: recData, reload: reloadRec } = useApi<{ results: any[] } | any[]>(companyId ? `/banking/reconciliations/?company=${companyId}` : null, [companyId])
  const banks = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const txs = useMemo(() => Array.isArray(txData) ? txData : txData?.results ?? [], [txData])
  const accounts = useMemo(() => Array.isArray(accData) ? accData : accData?.results ?? [], [accData])
  const currencies = useMemo(() => Array.isArray(curData) ? curData : curData?.results ?? [], [curData])
  const recs = useMemo(() => Array.isArray(recData) ? recData : recData?.results ?? [], [recData])
  const [open, setOpen] = useState(false)
  const [txOpen, setTxOpen] = useState(false)
  const [recOpen, setRecOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ name: '', bank_name: 'BANDEC', number: '', currency: '', account: '', opening_balance: '0' })
  const [txForm, setTxForm] = useState({ bank_account: '', date: today(), description: '', transaction_type: 'DEPOSIT', amount: '', reference: '', contra_account: '' })
  const [recForm, setRecForm] = useState({ bank_account: '', period_start: today().slice(0, 8) + '01', period_end: today(), bank_balance: '', notes: '' })

  const totalBalance = banks.reduce((s, b) => s + Number(b.balance), 0)
  const cashAccounts = accounts.filter((a) => a.postable && (a.code.startsWith('109') || a.code.startsWith('101')))

  async function createAccount(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/banking/accounts/', { method: 'POST', body: JSON.stringify({ ...form, company: companyId, currency: Number(form.currency), account: form.account ? Number(form.account) : null }) })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function createTx(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/banking/transactions/', { method: 'POST', body: JSON.stringify({ company: companyId, bank_account: Number(txForm.bank_account), date: txForm.date, description: txForm.description, transaction_type: txForm.transaction_type, amount: txForm.amount, reference: txForm.reference, contra_account: txForm.contra_account ? Number(txForm.contra_account) : null }) })
      setTxOpen(false); reloadTx()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function createRec(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/banking/reconciliations/', { method: 'POST', body: JSON.stringify({ company: companyId, bank_account: Number(recForm.bank_account), period_start: recForm.period_start, period_end: recForm.period_end, bank_balance: recForm.bank_balance, notes: recForm.notes }) })
      setRecOpen(false); reloadRec()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function reconcile(tx: BankTransaction) {
    await api(`/banking/transactions/${tx.id}/reconcile/`, { method: 'POST' })
    reloadTx()
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Bancos y conciliación" subtitle="Cuentas bancarias, movimientos y conciliación"
        actions={<>
          <Button variant="secondary" onClick={() => { setRecOpen(true); setError('') }}>Conciliar</Button>
          <Button onClick={() => { setOpen(true); setError('') }}><Plus size={16} /> Nueva cuenta</Button>
        </>} />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <StatCard label="Saldo total en bancos" value={money(totalBalance)} icon={<Wallet size={20} />} tone="green" />
        <StatCard label="Cuentas bancarias" value={String(banks.length)} icon={<Wallet size={20} />} tone="blue" />
        <StatCard label="Movimientos" value={String(txs.length)} icon={<ArrowUpRight size={20} />} tone="violet" />
      </div>
      <div className="mb-4"><Tabs value={tab} onChange={setTab} tabs={[{ id: 'accounts', label: 'Cuentas', count: banks.length }, { id: 'transactions', label: 'Movimientos', count: txs.length }, { id: 'recon', label: 'Conciliaciones', count: recs.length }]} /></div>

      {tab === 'accounts' && (
        <Card>
          {banks.length === 0 ? <EmptyState title="Sin cuentas bancarias" description="Registre sus cuentas para controlar los saldos." action={<Button onClick={() => setOpen(true)}><Plus size={16} /> Nueva cuenta</Button>} /> : (
            <div className="grid gap-4 p-5 sm:grid-cols-2 xl:grid-cols-3">
              {banks.map((b) => (
                <div key={b.id} className="rounded-2xl border border-slate-200 dark:border-slate-700 p-5">
                  <div className="flex items-center justify-between"><Badge tone="blue">{b.currency_code}</Badge><span className="text-xs text-slate-400">{b.bank_name}</span></div>
                  <p className="mt-3 text-lg font-bold text-slate-900 dark:text-slate-100">{b.name}</p>
                  <p className="text-xs text-slate-400">{b.number || 'Sin número'}</p>
                  <p className="mt-4 text-2xl font-bold tracking-tight text-brand-700">{money(b.balance)}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {tab === 'transactions' && (
        <Card>
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 px-5 py-3">
            <h3 className="text-sm font-semibold">Movimientos bancarios</h3>
            <Button variant="secondary" onClick={() => { setTxOpen(true); setTxForm({ ...txForm, bank_account: banks[0] ? String(banks[0].id) : '' }); setError('') }}><Plus size={15} /> Nuevo movimiento</Button>
          </div>
          {txs.length === 0 ? <EmptyState title="Sin movimientos" description="Registre depósitos, retiros y comisiones." /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Fecha</th><th>Descripción</th><th>Tipo</th><th className="text-right">Débito</th><th className="text-right">Crédito</th><th>Conciliado</th><th></th></tr></thead>
                <tbody>
                  {txs.map((t) => (
                    <tr key={t.id}>
                      <td className="text-slate-500 dark:text-slate-400">{date(t.date)}</td><td>{t.description}</td>
                      <td><Badge tone={Number(t.debit) > 0 ? 'green' : 'amber'}>{t.transaction_type}</Badge></td>
                      <td className="text-right tabular-nums">{Number(t.debit) ? money(t.debit) : '—'}</td>
                      <td className="text-right tabular-nums">{Number(t.credit) ? money(t.credit) : '—'}</td>
                      <td>{t.reconciled ? <Badge tone="green">Sí</Badge> : <Badge>No</Badge>}</td>
                      <td>{!t.reconciled && <button onClick={() => reconcile(t)} className="rounded-lg p-1.5 text-slate-400 hover:bg-emerald-50 hover:text-emerald-600" title="Marcar conciliado"><CheckCircle2 size={16} /></button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {tab === 'recon' && (
        <Card>
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 px-5 py-3">
            <h3 className="text-sm font-semibold">Conciliaciones</h3>
            <Button variant="secondary" onClick={() => { setRecOpen(true); setError('') }}><Plus size={15} /> Nueva conciliación</Button>
          </div>
          {recs.length === 0 ? <EmptyState title="Sin conciliaciones" description="Compare el saldo del banco con los libros." /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Cuenta</th><th>Período</th><th className="text-right">Saldo banco</th><th className="text-right">Saldo libros</th><th className="text-right">Diferencia</th></tr></thead>
                <tbody>
                  {recs.map((r: any) => (
                    <tr key={r.id}><td>{banks.find((b) => b.id === r.bank_account)?.name ?? r.bank_account}</td><td className="text-slate-500 dark:text-slate-400">{date(r.period_start)} – {date(r.period_end)}</td><td className="text-right tabular-nums">{money(r.bank_balance)}</td><td className="text-right tabular-nums">{money(r.book_balance)}</td><td className={`text-right font-semibold tabular-nums ${Number(r.difference) !== 0 ? 'text-rose-600' : 'text-emerald-600'}`}>{money(r.difference)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Nueva cuenta bancaria">
        <form onSubmit={createAccount} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Nombre" className="col-span-2"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Banco"><Input value={form.bank_name} onChange={(e) => setForm({ ...form, bank_name: e.target.value })} /></Field>
            <Field label="Número de cuenta"><Input value={form.number} onChange={(e) => setForm({ ...form, number: e.target.value })} /></Field>
            <Field label="Moneda"><Select required value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value })}><option value="">Seleccione…</option>{currencies.map((c: any) => <option key={c.id} value={c.id}>{c.code}</option>)}</Select></Field>
            <Field label="Cuenta contable"><Select value={form.account} onChange={(e) => setForm({ ...form, account: e.target.value })}><option value="">Automática (109)</option>{cashAccounts.map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}</Select></Field>
            <Field label="Saldo inicial" className="col-span-2"><Input type="number" step="0.01" value={form.opening_balance} onChange={(e) => setForm({ ...form, opening_balance: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Crear cuenta</Button></div>
        </form>
      </Modal>

      <Modal open={txOpen} onClose={() => setTxOpen(false)} title="Nuevo movimiento bancario">
        <form onSubmit={createTx} className="space-y-4">
          <Field label="Cuenta bancaria"><Select required value={txForm.bank_account} onChange={(e) => setTxForm({ ...txForm, bank_account: e.target.value })}><option value="">Seleccione…</option>{banks.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</Select></Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Fecha"><Input type="date" value={txForm.date} onChange={(e) => setTxForm({ ...txForm, date: e.target.value })} /></Field>
            <Field label="Tipo"><Select value={txForm.transaction_type} onChange={(e) => setTxForm({ ...txForm, transaction_type: e.target.value })}><option value="DEPOSIT">Depósito</option><option value="WITHDRAWAL">Retiro</option><option value="TRANSFER_IN">Transferencia recibida</option><option value="TRANSFER_OUT">Transferencia enviada</option><option value="FEE">Comisión</option><option value="INTEREST">Interés</option></Select></Field>
            <Field label="Importe" className="col-span-2"><Input type="number" step="0.01" required value={txForm.amount} onChange={(e) => setTxForm({ ...txForm, amount: e.target.value })} /></Field>
            <Field label="Descripción" className="col-span-2"><Input required value={txForm.description} onChange={(e) => setTxForm({ ...txForm, description: e.target.value })} /></Field>
            <Field label="Cuenta contrapartida" className="col-span-2"><Select value={txForm.contra_account} onChange={(e) => setTxForm({ ...txForm, contra_account: e.target.value })}><option value="">Automática</option>{accounts.filter((a) => a.postable).map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}</Select></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setTxOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Registrar</Button></div>
        </form>
      </Modal>

      <Modal open={recOpen} onClose={() => setRecOpen(false)} title="Nueva conciliación bancaria">
        <form onSubmit={createRec} className="space-y-4">
          <Field label="Cuenta bancaria"><Select required value={recForm.bank_account} onChange={(e) => setRecForm({ ...recForm, bank_account: e.target.value })}><option value="">Seleccione…</option>{banks.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</Select></Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Inicio"><Input type="date" value={recForm.period_start} onChange={(e) => setRecForm({ ...recForm, period_start: e.target.value })} /></Field>
            <Field label="Fin"><Input type="date" value={recForm.period_end} onChange={(e) => setRecForm({ ...recForm, period_end: e.target.value })} /></Field>
            <Field label="Saldo según banco" className="col-span-2"><Input type="number" step="0.01" required value={recForm.bank_balance} onChange={(e) => setRecForm({ ...recForm, bank_balance: e.target.value })} /></Field>
            <Field label="Notas" className="col-span-2"><Input value={recForm.notes} onChange={(e) => setRecForm({ ...recForm, notes: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setRecOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Calcular conciliación</Button></div>
        </form>
      </Modal>
    </div>
  )
}
