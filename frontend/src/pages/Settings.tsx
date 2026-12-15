import { FormEvent, useEffect, useMemo, useState } from 'react'
import { Save, Plus, Building2, Coins, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import { useAuth, useCompanyId } from '../hooks/useAuth'
import { CanWrite, CanAdmin } from '../components/Can'
import { useApi } from '../hooks/useApi'
import { Card, CardHeader, PageHeader, Spinner, Button, Input, Select, Field, Badge, Alert, Tabs, Modal, EmptyState } from '../components/ui'
import { date, number, today } from '../utils/format'
import type { Company } from '../types'

export default function Settings() {
  const { company, refresh } = useAuth()
  const companyId = useCompanyId()
  const [tab, setTab] = useState('company')
  const { data: curData, loading: loadingCur } = useApi<{ results: any[] } | any[]>('/currencies/')
  const { data: rateData, loading: loadingRates, reload: reloadRates } = useApi<{ results: any[] } | any[]>(companyId ? `/exchange-rates/?currency=&` : null, [companyId])
  const currencies = useMemo(() => Array.isArray(curData) ? curData : curData?.results ?? [], [curData])
  const rates = useMemo(() => Array.isArray(rateData) ? rateData : rateData?.results ?? [], [rateData])
  const [form, setForm] = useState<any>({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [rateOpen, setRateOpen] = useState(false)
  const [rateForm, setRateForm] = useState({ currency: '', date: today(), rate: '', source: 'MANUAL', note: '' })

  useEffect(() => {
    if (company) setForm({
      name: company.name, trade_name: company.trade_name ?? '', code: company.code ?? '',
      address: company.address ?? '', municipality: company.municipality ?? '', province: company.province ?? '',
      phone: company.phone ?? '', email: company.email ?? '', fiscal_regime: company.fiscal_regime ?? 'MIPYME',
      functional_currency: company.functional_currency ?? '',
    })
  }, [company])

  async function saveCompany(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError(''); setOk('')
    try {
      await api(`/companies/${companyId}/`, { method: 'PATCH', body: JSON.stringify({ ...form, functional_currency: form.functional_currency ? Number(form.functional_currency) : null }) })
      await refresh(); setOk('Datos de la empresa actualizados.')
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  async function createRate(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api('/exchange-rates/', { method: 'POST', body: JSON.stringify({ currency: Number(rateForm.currency), date: rateForm.date, rate: rateForm.rate, source: rateForm.source, note: rateForm.note }) })
      setRateOpen(false); reloadRates()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (!company) return <Spinner />

  return (
    <div>
      <PageHeader title="Configuración" subtitle="Datos de la empresa, monedas, tasas y seguridad" />
      <div className="mb-4"><Tabs value={tab} onChange={setTab} tabs={[{ id: 'company', label: 'Empresa' }, { id: 'rates', label: 'Monedas y tasas' }, { id: 'security', label: 'Seguridad' }]} /></div>

      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {ok && <div className="mb-4"><Alert tone="green">{ok}</Alert></div>}

      {tab === 'company' && (
        <Card>
          <CardHeader title="Datos de la empresa" subtitle="Información fiscal y de contacto" />
          <form onSubmit={saveCompany} className="space-y-4 p-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Razón social"><Input value={form.name ?? ''} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
              <Field label="Nombre comercial"><Input value={form.trade_name ?? ''} onChange={(e) => setForm({ ...form, trade_name: e.target.value })} /></Field>
              <Field label="Código / NIT"><Input value={form.code ?? ''} onChange={(e) => setForm({ ...form, code: e.target.value })} /></Field>
              <Field label="Régimen fiscal">
                <Select value={form.fiscal_regime ?? 'MIPYME'} onChange={(e) => setForm({ ...form, fiscal_regime: e.target.value })}>
                  <option value="MIPYME">MIPYME</option><option value="CNA">CNA</option><option value="TCP">TCP</option>
                </Select>
              </Field>
              <Field label="Moneda funcional">
                <Select value={form.functional_currency ?? ''} onChange={(e) => setForm({ ...form, functional_currency: e.target.value })}>
                  <option value="">Sin definir</option>
                  {currencies.map((c: any) => <option key={c.id} value={c.id}>{c.code} · {c.name}</option>)}
                </Select>
              </Field>
              <Field label="Teléfono"><Input value={form.phone ?? ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
              <Field label="Correo"><Input type="email" value={form.email ?? ''} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
              <Field label="Municipio"><Input value={form.municipality ?? ''} onChange={(e) => setForm({ ...form, municipality: e.target.value })} /></Field>
              <Field label="Provincia"><Input value={form.province ?? ''} onChange={(e) => setForm({ ...form, province: e.target.value })} /></Field>
              <Field label="Dirección" className="sm:col-span-2"><Input value={form.address ?? ''} onChange={(e) => setForm({ ...form, address: e.target.value })} /></Field>
            </div>
            <div className="flex justify-end"><Button type="submit" loading={saving}><Save size={16} /> Guardar cambios</Button></div>
          </form>
        </Card>
      )}

      {tab === 'rates' && (
        <div className="grid gap-6 xl:grid-cols-3">
          <Card className="xl:col-span-2">
            <CardHeader title="Tasas de cambio" subtitle="Segmento I (BCC), Segmento II y mercado informal" actions={<Button variant="secondary" onClick={() => { setRateOpen(true); setError('') }}><Plus size={15} /> Nueva tasa</Button>} />
            {loadingRates ? <Spinner /> : rates.length === 0 ? <EmptyState title="Sin tasas" description="Registre las tasas de cambio vigentes." /> : (
              <div className="overflow-x-auto">
                <table className="table-base">
                  <thead><tr><th>Fecha</th><th>Moneda</th><th className="text-right">Tasa (CUP)</th><th>Fuente</th><th>Nota</th></tr></thead>
                  <tbody>
                    {rates.map((r: any) => (
                      <tr key={r.id}><td className="text-slate-500 dark:text-slate-400">{date(r.date)}</td><td className="font-semibold">{r.currency_code}</td><td className="text-right font-semibold tabular-nums">{number(r.rate, 4)}</td><td><Badge tone={r.source === 'BCC' ? 'green' : r.source === 'INFORMAL' ? 'amber' : 'blue'}>{r.source}</Badge></td><td className="text-slate-500 dark:text-slate-400">{r.note}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
          <Card>
            <CardHeader title="Monedas" subtitle="Catálogo del sistema" />
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {loadingCur ? <Spinner /> : currencies.map((c: any) => (
                <div key={c.id} className="flex items-center justify-between px-5 py-3">
                  <div><p className="text-sm font-semibold">{c.code}</p><p className="text-xs text-slate-400">{c.name}</p></div>
                  <div className="text-right">{c.is_crypto && <Badge tone="violet">Cripto</Badge>}<p className="mt-1 text-xs text-slate-400">{c.decimals} decimales</p></div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === 'security' && (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader title="Seguridad de la cuenta" subtitle="Autenticación por token" />
            <div className="space-y-3 p-5 text-sm text-slate-600 dark:text-slate-300">
              <div className="flex items-center gap-3 rounded-xl bg-emerald-50 p-4 text-emerald-700"><ShieldCheck size={20} /><span>Acceso protegido con token y sesión. Cambie la contraseña del usuario administrador en producción.</span></div>
              <p>El sistema está diseñado para funcionar en la red local del negocio. Se recomienda:</p>
              <ul className="list-disc space-y-1 pl-5 text-slate-500 dark:text-slate-400">
                <li>Usar HTTPS en la red local.</li>
                <li>Realizar copias de seguridad diarias de la base de datos.</li>
                <li>Asignar roles de administrador, contador y consulta.</li>
                <li>Mantener actualizado el sistema y las tasas de cambio.</li>
              </ul>
            </div>
          </Card>
          <Card>
            <CardHeader title="Respaldo y datos" subtitle="Operación sin internet" />
            <div className="space-y-4 p-5 text-sm text-slate-600 dark:text-slate-300">
              <div className="flex items-center gap-3 rounded-xl bg-slate-50 dark:bg-slate-950 p-4"><Building2 size={20} className="text-slate-500 dark:text-slate-400" /><span>Empresa: <strong>{company.name}</strong> ({company.code})</span></div>
              <div className="flex items-center gap-3 rounded-xl bg-slate-50 dark:bg-slate-950 p-4"><Coins size={20} className="text-slate-500 dark:text-slate-400" /><span>Moneda funcional: <strong>{currencies.find((c: any) => c.id === company.functional_currency)?.code ?? 'CUP'}</strong></span></div>
              <p>La base de datos puede respaldarse con el comando <code className="rounded bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 text-xs">docker compose exec backend python manage.py dumpdata</code>.</p>
            </div>
          </Card>
        </div>
      )}

      <Modal open={rateOpen} onClose={() => setRateOpen(false)} title="Nueva tasa de cambio">
        <form onSubmit={createRate} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Moneda"><Select required value={rateForm.currency} onChange={(e) => setRateForm({ ...rateForm, currency: e.target.value })}><option value="">Seleccione…</option>{currencies.filter((c: any) => c.code !== 'CUP').map((c: any) => <option key={c.id} value={c.id}>{c.code}</option>)}</Select></Field>
            <Field label="Fecha"><Input type="date" value={rateForm.date} onChange={(e) => setRateForm({ ...rateForm, date: e.target.value })} /></Field>
            <Field label="Tasa (CUP por 1 unidad)"><Input type="number" step="0.00000001" required value={rateForm.rate} onChange={(e) => setRateForm({ ...rateForm, rate: e.target.value })} /></Field>
            <Field label="Fuente"><Select value={rateForm.source} onChange={(e) => setRateForm({ ...rateForm, source: e.target.value })}><option value="BCC">BCC · Segmento I/II</option><option value="CADECA">CADECA</option><option value="INFORMAL">Mercado informal</option><option value="MANUAL">Manual</option></Select></Field>
            <Field label="Nota" className="col-span-2"><Input value={rateForm.note} onChange={(e) => setRateForm({ ...rateForm, note: e.target.value })} /></Field>
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setRateOpen(false)}>Cancelar</Button><Button type="submit" loading={saving}>Guardar tasa</Button></div>
        </form>
      </Modal>
    </div>
  )
}
