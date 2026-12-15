import { FormEvent, useMemo, useState } from 'react'
import { Plus, Eye, CheckCircle2, Banknote, Users as UsersIcon } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, Tabs, StatCard } from '../components/ui'
import { money, date, today, monthName, statusLabel } from '../utils/format'
import type { Employee, Payroll } from '../types'

export default function PayrollPage() {
  const companyId = useCompanyId()
  const now = new Date()
  const [tab, setTab] = useState('payrolls')
  const { data, loading, reload } = useApi<{ results: Payroll[] } | Payroll[]>(companyId ? `/payroll/payrolls/?company=${companyId}` : null, [companyId])
  const { data: empData, reload: reloadEmp } = useApi<{ results: Employee[] } | Employee[]>(companyId ? `/payroll/employees/?company=${companyId}` : null, [companyId])
  const payrolls = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const employees = useMemo(() => Array.isArray(empData) ? empData : empData?.results ?? [], [empData])
  const [open, setOpen] = useState(false)
  const [empOpen, setEmpOpen] = useState(false)
  const [selected, setSelected] = useState<Payroll | null>(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ month: String(now.getMonth() + 1), year: String(now.getFullYear()), date: today() })
  const [empForm, setEmpForm] = useState({ name: '', code: '', position: '', department: '', base_salary: '0', tax_id: '' })

  async function generate(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/payroll/payrolls/', { method: 'POST', body: JSON.stringify({ company: companyId, month: Number(form.month), year: Number(form.year), date: form.date }) })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function action(p: Payroll, kind: 'approve' | 'pay') {
    setError('')
    try {
      await api(`/payroll/payrolls/${p.id}/${kind}/`, { method: 'POST', body: JSON.stringify(kind === 'pay' ? { date: today() } : {}) })
      reload()
    } catch (e: any) { setError(e.message) }
  }

  async function createEmployee(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/payroll/employees/', { method: 'POST', body: JSON.stringify({ ...empForm, company: companyId }) })
      setEmpOpen(false); setEmpForm({ name: '', code: '', position: '', department: '', base_salary: '0', tax_id: '' }); reloadEmp()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />
  const totalNet = payrolls.reduce((s, p) => s + Number(p.net_total), 0)
  const totalSS = payrolls.reduce((s, p) => s + Number(p.employer_ss_total), 0)

  return (
    <div>
      <PageHeader title="Nómina" subtitle="Salarios, retenciones y contribuciones de seguridad social"
        actions={<>
          <Button variant="secondary" onClick={() => { setEmpOpen(true); setError('') }}><UsersIcon size={16} /> Nuevo empleado</Button>
          <Button onClick={() => { setOpen(true); setError('') }}><Plus size={16} /> Calcular nómina</Button>
        </>} />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Empleados activos" value={String(employees.filter((e) => e.active).length)} icon={<UsersIcon size={20} />} tone="blue" />
        <StatCard label="Nóminas" value={String(payrolls.length)} icon={<Banknote size={20} />} tone="green" />
        <StatCard label="Neto pagado" value={money(totalNet)} icon={<Banknote size={20} />} tone="violet" />
        <StatCard label="Seguridad social" value={money(totalSS)} hint="14% sobre salarios" icon={<CheckCircle2 size={20} />} tone="amber" />
      </div>

      <div className="mb-4"><Tabs value={tab} onChange={setTab} tabs={[{ id: 'payrolls', label: 'Nóminas', count: payrolls.length }, { id: 'employees', label: 'Empleados', count: employees.length }]} /></div>

      {tab === 'payrolls' ? (
        <Card>
          {payrolls.length === 0 ? <EmptyState title="Sin nóminas" description="Calcule la nómina del mes para comenzar." action={<Button onClick={() => setOpen(true)}><Plus size={16} /> Calcular nómina</Button>} /> : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead><tr><th>Número</th><th>Período</th><th>Estado</th><th className="text-right">Devengado</th><th className="text-right">Deducciones</th><th className="text-right">Neto</th><th></th></tr></thead>
                <tbody>
                  {payrolls.map((p) => (
                    <tr key={p.id}>
                      <td className="font-semibold text-slate-900 dark:text-slate-100">{p.number}</td>
                      <td>{monthName(p.month)} {p.year}</td>
                      <td><Badge tone={p.status === 'PAID' ? 'green' : p.status === 'APPROVED' ? 'blue' : 'amber'}>{statusLabel[p.status] ?? p.status}</Badge></td>
                      <td className="text-right tabular-nums">{money(p.gross_total)}</td>
                      <td className="text-right tabular-nums">{money(p.deductions_total)}</td>
                      <td className="text-right font-semibold tabular-nums">{money(p.net_total)}</td>
                      <td>
                        <div className="flex justify-end gap-1">
                          <button onClick={() => setSelected(p)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200" title="Ver detalle"><Eye size={16} /></button>
                          {p.status === 'DRAFT' && <button onClick={() => action(p, 'approve')} className="rounded-lg p-1.5 text-slate-400 hover:bg-blue-50 hover:text-blue-600" title="Aprobar y contabilizar"><CheckCircle2 size={16} /></button>}
                          {p.status === 'APPROVED' && <button onClick={() => action(p, 'pay')} className="rounded-lg p-1.5 text-slate-400 hover:bg-emerald-50 hover:text-emerald-600" title="Pagar nómina"><Banknote size={16} /></button>}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Empleado</th><th>Cargo</th><th>Área</th><th className="text-right">Salario básico</th><th>Estado</th></tr></thead>
              <tbody>
                {employees.map((e) => (
                  <tr key={e.id}><td className="font-medium">{e.name}</td><td className="text-slate-500 dark:text-slate-400">{e.position || '—'}</td><td className="text-slate-500 dark:text-slate-400">{e.department || '—'}</td><td className="text-right tabular-nums">{money(e.base_salary)}</td><td>{e.active ? <Badge tone="green">Activo</Badge> : <Badge>Inactivo</Badge>}</td></tr>
                ))}
              </tbody>
            </table>
            {employees.length === 0 && <EmptyState title="Sin empleados" description="Registre los empleados para calcular la nómina." />}
          </div>
        </Card>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Calcular nómina">
        <form onSubmit={generate} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Mes">
              <Select value={form.month} onChange={(e) => setForm({ ...form, month: e.target.value })}>
                {Array.from({ length: 12 }, (_, i) => <option key={i + 1} value={i + 1}>{monthName(i + 1)}</option>)}
              </Select>
            </Field>
            <Field label="Año"><Input type="number" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} /></Field>
          </div>
          <Field label="Fecha de cálculo"><Input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></Field>
          <p className="rounded-xl bg-slate-50 dark:bg-slate-950 p-3 text-xs text-slate-500 dark:text-slate-400">Se calcularán IIP, contribución especial a la seguridad social, 14% de SS patronal y 5% de IFT para todos los empleados activos.</p>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Calcular</Button></div>
        </form>
      </Modal>

      <Modal open={empOpen} onClose={() => setEmpOpen(false)} title="Nuevo empleado">
        <form onSubmit={createEmployee} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Nombre completo" className="col-span-2"><Input required value={empForm.name} onChange={(e) => setEmpForm({ ...empForm, name: e.target.value })} /></Field>
            <Field label="Código"><Input value={empForm.code} onChange={(e) => setEmpForm({ ...empForm, code: e.target.value })} /></Field>
            <Field label="CI"><Input value={empForm.tax_id} onChange={(e) => setEmpForm({ ...empForm, tax_id: e.target.value })} /></Field>
            <Field label="Cargo"><Input value={empForm.position} onChange={(e) => setEmpForm({ ...empForm, position: e.target.value })} /></Field>
            <Field label="Área"><Input value={empForm.department} onChange={(e) => setEmpForm({ ...empForm, department: e.target.value })} /></Field>
            <Field label="Salario básico mensual" className="col-span-2"><Input type="number" step="0.01" value={empForm.base_salary} onChange={(e) => setEmpForm({ ...empForm, base_salary: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setEmpOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Crear empleado</Button></div>
        </form>
      </Modal>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Nómina ${selected?.number ?? ''}`} wide>
        {selected && (
          <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700">
            <table className="table-base">
              <thead><tr><th>Empleado</th><th className="text-right">Devengado</th><th className="text-right">IIP</th><th className="text-right">SS especial</th><th className="text-right">Neto</th><th className="text-right">SS patronal</th><th className="text-right">IFT</th></tr></thead>
              <tbody>
                {selected.lines.map((l) => (
                  <tr key={l.id}><td className="font-medium">{l.employee_name}</td><td className="text-right tabular-nums">{money(l.gross)}</td><td className="text-right tabular-nums">{money(l.iip)}</td><td className="text-right tabular-nums">{money(l.special_ss)}</td><td className="text-right font-semibold tabular-nums">{money(l.net)}</td><td className="text-right tabular-nums">{money(l.employer_ss)}</td><td className="text-right tabular-nums">{money(l.ift)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Modal>
    </div>
  )
}
