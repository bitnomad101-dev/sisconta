import { FormEvent, useMemo, useState } from 'react'
import { Plus, Search, BookOpen } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, Tabs } from '../components/ui'
import { money } from '../utils/format'
import type { Account } from '../types'

const typeLabels: Record<string, string> = {
  ASSET: 'Activo', LIABILITY: 'Pasivo', EQUITY: 'Patrimonio',
  INCOME: 'Ingreso', EXPENSE: 'Gasto', COST: 'Costo', ORDER: 'Orden',
}
const typeTones: Record<string, 'green' | 'red' | 'blue' | 'violet' | 'amber' | 'slate'> = {
  ASSET: 'green', LIABILITY: 'red', EQUITY: 'violet', INCOME: 'blue', EXPENSE: 'amber', COST: 'slate', ORDER: 'slate',
}

export default function Accounts() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: Account[] } | Account[]>(companyId ? `/accounting/accounts/?company=${companyId}` : null, [companyId])
  const accounts = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const [q, setQ] = useState('')
  const [type, setType] = useState('ALL')
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ code: '', name: '', account_type: 'ASSET', nature: 'D', parent: '', postable: true, opening_balance: '0' })

  const filtered = accounts.filter((a) => {
    const matchQ = !q || a.code.includes(q) || a.name.toLowerCase().includes(q.toLowerCase())
    const matchType = type === 'ALL' || a.account_type === type
    return matchQ && matchType
  })

  async function save(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/accounting/accounts/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, code: form.code, name: form.name, account_type: form.account_type,
          nature: form.nature, parent: form.parent ? Number(form.parent) : null,
          postable: form.postable, opening_balance: form.opening_balance,
        }),
      })
      setOpen(false)
      setForm({ code: '', name: '', account_type: 'ASSET', nature: 'D', parent: '', postable: true, opening_balance: '0' })
      reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Plan de cuentas" subtitle="Nomenclador conforme a la Resolución 494/2016 del MFP"
        actions={<CanWrite><Button onClick={() => setOpen(true)}><Plus size={16} /> Nueva cuenta</Button></CanWrite>} />

      <Card>
        <div className="flex flex-col gap-3 border-b border-slate-100 dark:border-slate-800 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative max-w-sm flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input placeholder="Buscar por código o nombre…" className="pl-9" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <Tabs value={type} onChange={setType} tabs={[
            { id: 'ALL', label: 'Todas', count: accounts.length },
            { id: 'ASSET', label: 'Activo' }, { id: 'LIABILITY', label: 'Pasivo' },
            { id: 'EQUITY', label: 'Patrimonio' }, { id: 'INCOME', label: 'Ingresos' },
            { id: 'EXPENSE', label: 'Gastos' },
          ]} />
        </div>
        {filtered.length === 0 ? <EmptyState title="Sin cuentas" description="Ajuste la búsqueda o cree una nueva cuenta." /> : (
          <div className="max-h-[70vh] overflow-auto">
            <table className="table-base">
              <thead className="sticky top-0 z-10"><tr><th>Código</th><th>Nombre</th><th>Tipo</th><th>Naturaleza</th><th>Movimientos</th><th className="text-right">Saldo inicial</th></tr></thead>
              <tbody>
                {filtered.map((a) => (
                  <tr key={a.id}>
                    <td className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">{a.code}</td>
                    <td className={a.postable ? 'font-medium text-slate-800 dark:text-slate-100' : 'font-semibold text-slate-900 dark:text-slate-100'} style={{ paddingLeft: `${8 + (a.code.split('.').length - 1) * 18}px` }}>{a.name}</td>
                    <td><Badge tone={typeTones[a.account_type]}>{typeLabels[a.account_type]}</Badge></td>
                    <td className="text-slate-500 dark:text-slate-400">{a.nature === 'D' ? 'Deudora' : a.nature === 'C' ? 'Acreedora' : 'Mixta'}</td>
                    <td>{a.postable ? <Badge tone="green">Sí</Badge> : <span className="text-xs text-slate-400">Agrupación</span>}</td>
                    <td className="text-right tabular-nums">{money(a.opening_balance)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title="Nueva cuenta contable">
        <form onSubmit={save} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Código"><Input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="Ej. 109.01" /></Field>
            <Field label="Tipo">
              <Select value={form.account_type} onChange={(e) => setForm({ ...form, account_type: e.target.value })}>
                {Object.entries(typeLabels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </Select>
            </Field>
          </div>
          <Field label="Nombre"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Naturaleza">
              <Select value={form.nature} onChange={(e) => setForm({ ...form, nature: e.target.value })}>
                <option value="D">Deudora</option><option value="C">Acreedora</option><option value="M">Mixta</option>
              </Select>
            </Field>
            <Field label="Cuenta padre">
              <Select value={form.parent} onChange={(e) => setForm({ ...form, parent: e.target.value })}>
                <option value="">— Ninguna —</option>
                {accounts.filter((a) => !a.postable).map((a) => <option key={a.id} value={a.id}>{a.code} {a.name}</option>)}
              </Select>
            </Field>
          </div>
          <Field label="Saldo inicial"><Input type="number" step="0.01" value={form.opening_balance} onChange={(e) => setForm({ ...form, opening_balance: e.target.value })} /></Field>
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input type="checkbox" checked={form.postable} onChange={(e) => setForm({ ...form, postable: e.target.checked })} className="rounded border-slate-300" />
            Acepta movimientos contables
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={saving}>Crear cuenta</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
