import { FormEvent, useMemo, useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Plus, Trash2, ArrowLeft, Save } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Alert } from '../components/ui'
import { money, today } from '../utils/format'
import type { Account, Contact } from '../types'

interface Line { account: string; description: string; debit: string; credit: string; contact: string }

const emptyLine = (): Line => ({ account: '', description: '', debit: '', credit: '', contact: '' })

export default function JournalEntryForm() {
  const companyId = useCompanyId()
  const navigate = useNavigate()
  const { data: accData } = useApi<{ results: Account[] } | Account[]>(companyId ? `/accounting/accounts/?company=${companyId}` : null, [companyId])
  const { data: conData } = useApi<{ results: Contact[] } | Contact[]>(companyId ? `/contacts/?company=${companyId}` : null, [companyId])
  const accounts = useMemo(() => (Array.isArray(accData) ? accData : accData?.results ?? []).filter((a) => a.postable), [accData])
  const contacts = useMemo(() => Array.isArray(conData) ? conData : conData?.results ?? [], [conData])
  const [date, setDate] = useState(today())
  const [description, setDescription] = useState('')
  const [reference, setReference] = useState('')
  const [lines, setLines] = useState<Line[]>([emptyLine(), emptyLine()])
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const totalDebit = lines.reduce((s, l) => s + Number(l.debit || 0), 0)
  const totalCredit = lines.reduce((s, l) => s + Number(l.credit || 0), 0)
  const balanced = Math.abs(totalDebit - totalCredit) < 0.01 && totalDebit > 0

  function update(i: number, key: keyof Line, value: string) {
    setLines((prev) => prev.map((l, idx) => idx === i ? { ...l, [key]: value } : l))
  }

  async function submit(e: FormEvent) {
    e.preventDefault(); setError('')
    if (!balanced) { setError('El asiento está desbalanceado o no tiene importes.'); return }
    if (lines.some((l) => !l.account)) { setError('Todas las líneas deben tener una cuenta.'); return }
    setSaving(true)
    try {
      await api('/accounting/entries/', {
        method: 'POST',
        body: JSON.stringify({
          company: companyId, date, description, reference,
          lines: lines.map((l) => ({
            account: Number(l.account), description: l.description,
            debit: l.debit || '0', credit: l.credit || '0',
            contact: l.contact ? Number(l.contact) : null,
          })),
        }),
      })
      navigate('/contabilidad/asientos')
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  return (
    <div>
      <PageHeader title="Nuevo asiento" subtitle="Registro manual por partida doble"
        actions={<Link to="/contabilidad/asientos"><Button variant="secondary"><ArrowLeft size={16} /> Volver</Button></Link>} />
      <form onSubmit={submit} className="space-y-5">
        {error && <Alert>{error}</Alert>}
        <Card className="p-5">
          <div className="grid gap-4 sm:grid-cols-4">
            <Field label="Fecha"><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} required /></Field>
            <Field label="Concepto" className="sm:col-span-2"><Input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Descripción del asiento" required /></Field>
            <Field label="Referencia"><Input value={reference} onChange={(e) => setReference(e.target.value)} placeholder="Opcional" /></Field>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 px-5 py-3">
            <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">Líneas del asiento</h3>
            <Button type="button" variant="secondary" onClick={() => setLines([...lines, emptyLine()])}><Plus size={15} /> Añadir línea</Button>
          </div>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th className="min-w-[240px]">Cuenta</th><th>Descripción</th><th>Tercero</th><th className="w-32 text-right">Debe</th><th className="w-32 text-right">Haber</th><th></th></tr></thead>
              <tbody>
                {lines.map((line, i) => (
                  <tr key={i}>
                    <td>
                      <Select value={line.account} onChange={(e) => update(i, 'account', e.target.value)} required>
                        <option value="">Seleccione cuenta…</option>
                        {accounts.map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
                      </Select>
                    </td>
                    <td><Input value={line.description} onChange={(e) => update(i, 'description', e.target.value)} placeholder="Detalle" /></td>
                    <td>
                      <Select value={line.contact} onChange={(e) => update(i, 'contact', e.target.value)}>
                        <option value="">—</option>
                        {contacts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                      </Select>
                    </td>
                    <td><Input type="number" step="0.01" min="0" className="text-right" value={line.debit} onChange={(e) => update(i, 'debit', e.target.value)} placeholder="0.00" /></td>
                    <td><Input type="number" step="0.01" min="0" className="text-right" value={line.credit} onChange={(e) => update(i, 'credit', e.target.value)} placeholder="0.00" /></td>
                    <td>
                      <button type="button" onClick={() => setLines(lines.filter((_, idx) => idx !== i))} className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"><Trash2 size={16} /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="bg-slate-50 dark:bg-slate-950">
                  <td colSpan={3} className="px-4 py-3 text-right text-sm font-semibold text-slate-600 dark:text-slate-300">Totales</td>
                  <td className="px-4 py-3 text-right font-bold tabular-nums">{money(totalDebit)}</td>
                  <td className="px-4 py-3 text-right font-bold tabular-nums">{money(totalCredit)}</td>
                  <td></td>
                </tr>
              </tfoot>
            </table>
          </div>
        </Card>

        <div className="flex items-center justify-between">
          <div className={`text-sm font-semibold ${balanced ? 'text-emerald-600' : 'text-amber-600'}`}>
            {balanced ? '✓ Asiento balanceado' : `Diferencia: ${money(Math.abs(totalDebit - totalCredit))}`}
          </div>
          <div className="flex gap-2">
            <Link to="/contabilidad/asientos"><Button type="button" variant="secondary">Cancelar</Button></Link>
            <Button type="submit" loading={saving}><Save size={16} /> Contabilizar asiento</Button>
          </div>
        </div>
      </form>
    </div>
  )
}
