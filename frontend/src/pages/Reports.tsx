import { useMemo, useState } from 'react'
import { Printer, Scale, TrendingUp, Landmark } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { Card, PageHeader, Spinner, Button, Input, Field, EmptyState, Tabs, Badge } from '../components/ui'
import { money, date, today } from '../utils/format'
import type { TrialBalanceRow, StatementItem } from '../types'

const yearStart = new Date().getFullYear() + '-01-01'

export default function Reports() {
  const companyId = useCompanyId()
  const [tab, setTab] = useState('trial')
  const [start, setStart] = useState(yearStart)
  const [end, setEnd] = useState(today())
  const [trial, setTrial] = useState<any>(null)
  const [income, setIncome] = useState<any>(null)
  const [balance, setBalance] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [loaded, setLoaded] = useState('')

  async function load(which: string) {
    if (!companyId) return
    setLoading(true); setError('')
    try {
      const q = `company=${companyId}&start=${start}&end=${end}`
      if (which === 'trial') setTrial(await api(`/accounting/reports/trial-balance/?${q}`))
      if (which === 'income') setIncome(await api(`/accounting/reports/income-statement/?${q}`))
      if (which === 'balance') setBalance(await api(`/accounting/reports/balance-sheet/?company=${companyId}&end=${end}`))
      setLoaded(which)
    } catch (e: any) { setError(e.message) } finally { setLoading(false) }
  }

  const active = loaded === tab
  const trialRows: TrialBalanceRow[] = trial?.rows ?? []

  return (
    <div>
      <PageHeader title="Reportes financieros" subtitle="Estados e informes conforme a NCIF"
        actions={<Button variant="secondary" onClick={() => window.print()}><Printer size={16} /> Imprimir</Button>} />
      <Card className="mb-5 p-5 print:hidden">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Field label="Desde"><Input type="date" value={start} onChange={(e) => setStart(e.target.value)} /></Field>
          <Field label="Hasta"><Input type="date" value={end} onChange={(e) => setEnd(e.target.value)} /></Field>
          <Button onClick={() => load(tab)} loading={loading}>Generar reporte</Button>
          <div className="sm:ml-auto"><Tabs value={tab} onChange={(t) => { setTab(t); setLoaded('') }} tabs={[
            { id: 'trial', label: 'Balance de comprobación' }, { id: 'income', label: 'Estado de resultados' }, { id: 'balance', label: 'Balance general' },
          ]} /></div>
        </div>
        {error && <p className="mt-3 text-sm text-rose-600">{error}</p>}
      </Card>

      {!active && !loading && <Card><EmptyState title="Genere el reporte" description="Seleccione el período y pulse Generar reporte." /></Card>}
      {loading && <Spinner label="Calculando…" />}

      {active && tab === 'trial' && trial && (
        <Card>
          <div className="border-b border-slate-100 dark:border-slate-800 px-5 py-4">
            <h3 className="text-base font-semibold">Balance de comprobación de saldos</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">{date(start)} – {date(end)}</p>
          </div>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Código</th><th>Cuenta</th><th className="text-right">Debe</th><th className="text-right">Haber</th><th className="text-right">Saldo</th></tr></thead>
              <tbody>
                {trialRows.map((r, i) => (
                  <tr key={i}><td className="font-mono text-xs font-semibold">{r.code}</td><td>{r.name}</td><td className="text-right tabular-nums">{money(r.debit)}</td><td className="text-right tabular-nums">{money(r.credit)}</td><td className={`text-right font-semibold tabular-nums ${Number(r.balance) < 0 ? 'text-rose-600' : ''}`}>{money(r.balance)}</td></tr>
                ))}
              </tbody>
              <tfoot><tr className="bg-slate-50 dark:bg-slate-950 font-bold"><td colSpan={2} className="px-4 py-3">Totales</td><td className="px-4 py-3 text-right tabular-nums">{money(trial.total_debit)}</td><td className="px-4 py-3 text-right tabular-nums">{money(trial.total_credit)}</td><td></td></tr></tfoot>
            </table>
          </div>
          {trialRows.length === 0 && <EmptyState title="Sin movimientos" description="No hay asientos contabilizados en el período." />}
        </Card>
      )}

      {active && tab === 'income' && income && (
        <Card>
          <div className="border-b border-slate-100 dark:border-slate-800 px-5 py-4">
            <h3 className="text-base font-semibold">Estado de resultados</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">{date(start)} – {date(end)}</p>
          </div>
          <div className="space-y-6 p-5">
            <Section title="Ingresos" items={income.income} total={income.total_income} tone="green" />
            <Section title="Costos de ventas" items={income.costs} total={income.total_costs} tone="amber" />
            <div className="flex justify-between border-y border-slate-200 dark:border-slate-700 py-2 text-sm font-bold"><span>Utilidad bruta</span><span>{money(income.gross_profit)}</span></div>
            <Section title="Gastos de operación" items={income.expenses} total={income.total_expenses} tone="red" />
            <div className={`flex justify-between rounded-xl px-4 py-3 text-base font-bold ${Number(income.net_profit) >= 0 ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
              <span>Resultado del período</span><span>{money(income.net_profit)}</span>
            </div>
          </div>
        </Card>
      )}

      {active && tab === 'balance' && balance && (
        <Card>
          <div className="border-b border-slate-100 dark:border-slate-800 px-5 py-4">
            <h3 className="text-base font-semibold">Balance general</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">Al {date(end)}</p>
          </div>
          <div className="grid gap-8 p-5 lg:grid-cols-2">
            <div className="space-y-6">
              <Section title="Activos" items={balance.assets} total={balance.total_assets} tone="green" />
            </div>
            <div className="space-y-6">
              <Section title="Pasivos" items={balance.liabilities} total={balance.total_liabilities} tone="red" />
              <Section title="Patrimonio" items={balance.equity} total={balance.total_equity} tone="violet" />
              <div className="flex justify-between border-t border-slate-200 dark:border-slate-700 pt-3 text-sm font-bold"><span>Pasivo + Patrimonio</span><span>{money(Number(balance.total_liabilities) + Number(balance.total_equity))}</span></div>
            </div>
          </div>
          <div className="border-t border-slate-100 dark:border-slate-800 px-5 py-3">
            <Badge tone={balance.balanced ? 'green' : 'red'}>{balance.balanced ? 'Balance cuadrado' : 'Balance descuadrado'}</Badge>
          </div>
        </Card>
      )}
    </div>
  )
}

function Section({ title, items, total, tone }: { title: string; items: StatementItem[]; total: string; tone: 'green' | 'red' | 'amber' | 'violet' }) {
  const colors = { green: 'text-emerald-600', red: 'text-rose-600', amber: 'text-amber-600', violet: 'text-violet-600' }
  return (
    <div>
      <h4 className={`mb-2 text-sm font-bold uppercase tracking-wide ${colors[tone]}`}>{title}</h4>
      <div className="divide-y divide-slate-100 dark:divide-slate-800 rounded-xl border border-slate-200 dark:border-slate-700">
        {items.map((it, i) => (
          <div key={i} className="flex items-center justify-between px-4 py-2.5 text-sm"><span><span className="mr-2 font-mono text-xs text-slate-400">{it.code}</span>{it.name}</span><span className="tabular-nums">{money(it.amount)}</span></div>
        ))}
        {items.length === 0 && <p className="px-4 py-3 text-sm text-slate-400">Sin movimientos.</p>}
        <div className="flex justify-between bg-slate-50 dark:bg-slate-950 px-4 py-2.5 text-sm font-bold"><span>Total {title.toLowerCase()}</span><span>{money(total)}</span></div>
      </div>
    </div>
  )
}
