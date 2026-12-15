import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Eye, Ban, FileText } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Badge, EmptyState, Modal, Alert } from '../components/ui'
import { money, date, statusLabel } from '../utils/format'
import type { JournalEntry } from '../types'

export default function Journal() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: JournalEntry[] } | JournalEntry[]>(companyId ? `/accounting/entries/?company=${companyId}` : null, [companyId])
  const entries = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const [q, setQ] = useState('')
  const [selected, setSelected] = useState<JournalEntry | null>(null)
  const [voiding, setVoiding] = useState<JournalEntry | null>(null)
  const [reason, setReason] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const filtered = entries.filter((e) => !q || e.number.toLowerCase().includes(q.toLowerCase()) || e.description.toLowerCase().includes(q.toLowerCase()))

  async function doVoid() {
    if (!voiding) return
    setBusy(true); setError('')
    try {
      await api(`/accounting/entries/${voiding.id}/void/`, { method: 'POST', body: JSON.stringify({ reason }) })
      setVoiding(null); setReason(''); reload()
    } catch (e: any) { setError(e.message) } finally { setBusy(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Libro diario" subtitle="Asientos contables por partida doble"
        actions={<CanWrite><Link to="/contabilidad/asientos/nuevo"><Button><Plus size={16} /> Nuevo asiento</Button></Link></CanWrite>} />
      <Card>
        <div className="flex items-center gap-3 border-b border-slate-100 dark:border-slate-800 p-4">
          <div className="relative max-w-sm flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input placeholder="Buscar asiento o concepto…" className="pl-9" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <span className="text-sm text-slate-400">{filtered.length} asientos</span>
        </div>
        {filtered.length === 0 ? <EmptyState title="Sin asientos" description="Registre su primer asiento contable." action={<Link to="/contabilidad/asientos/nuevo"><Button><Plus size={16} /> Nuevo asiento</Button></Link>} /> : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Número</th><th>Fecha</th><th>Concepto</th><th>Origen</th><th>Estado</th><th className="text-right">Debe</th><th className="text-right">Haber</th><th></th></tr></thead>
              <tbody>
                {filtered.map((e) => (
                  <tr key={e.id}>
                    <td className="font-semibold text-slate-900 dark:text-slate-100">{e.number}</td>
                    <td className="text-slate-500 dark:text-slate-400">{date(e.date)}</td>
                    <td className="max-w-xs truncate">{e.description}</td>
                    <td className="text-xs text-slate-500 dark:text-slate-400">{e.source}</td>
                    <td><Badge tone={e.status === 'POSTED' ? 'green' : e.status === 'VOID' ? 'red' : 'amber'}>{statusLabel[e.status]}</Badge></td>
                    <td className="text-right tabular-nums">{money(e.total_debit)}</td>
                    <td className="text-right tabular-nums">{money(e.total_credit)}</td>
                    <td>
                      <div className="flex justify-end gap-1">
                        <button onClick={() => setSelected(e)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200"><Eye size={16} /></button>
                        {e.status !== 'VOID' && <button onClick={() => { setVoiding(e); setError('') }} className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"><Ban size={16} /></button>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Asiento ${selected?.number ?? ''}`} wide>
        {selected && (
          <div>
            <div className="mb-4 grid grid-cols-2 gap-4 text-sm">
              <div><p className="text-xs text-slate-400">Fecha</p><p className="font-medium">{date(selected.date)}</p></div>
              <div><p className="text-xs text-slate-400">Estado</p><Badge tone={selected.status === 'POSTED' ? 'green' : 'amber'}>{statusLabel[selected.status]}</Badge></div>
              <div className="col-span-2"><p className="text-xs text-slate-400">Concepto</p><p className="font-medium">{selected.description}</p></div>
            </div>
            <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700">
              <table className="table-base">
                <thead><tr><th>Cuenta</th><th>Descripción</th><th className="text-right">Debe</th><th className="text-right">Haber</th></tr></thead>
                <tbody>
                  {selected.lines.map((l, i) => (
                    <tr key={i}>
                      <td><span className="font-mono text-xs text-slate-500 dark:text-slate-400">{l.account_code}</span> <span className="font-medium">{l.account_name}</span></td>
                      <td className="text-slate-500 dark:text-slate-400">{l.description}</td>
                      <td className="text-right tabular-nums">{Number(l.debit_cup ?? l.debit) ? money(l.debit_cup ?? l.debit) : '—'}</td>
                      <td className="text-right tabular-nums">{Number(l.credit_cup ?? l.credit) ? money(l.credit_cup ?? l.credit) : '—'}</td>
                    </tr>
                  ))}
                  <tr className="bg-slate-50 dark:bg-slate-950 font-semibold">
                    <td colSpan={2}>Totales</td>
                    <td className="text-right">{money(selected.total_debit)}</td>
                    <td className="text-right">{money(selected.total_credit)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={!!voiding} onClose={() => setVoiding(null)} title={`Anular asiento ${voiding?.number ?? ''}`}>
        <div className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <p className="text-sm text-slate-600 dark:text-slate-300">Se generará un asiento de reverso y el original quedará marcado como anulado. Indique el motivo:</p>
          <Input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Motivo de la anulación" />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setVoiding(null)}>Cancelar</Button>
            <Button variant="danger" loading={busy} onClick={doVoid}>Anular asiento</Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
