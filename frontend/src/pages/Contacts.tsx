import { FormEvent, useMemo, useState } from 'react'
import { Plus, Search, Pencil, Users } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { CanWrite } from '../components/Can'
import { Card, PageHeader, Spinner, Button, Input, Select, Field, Modal, Badge, EmptyState, Alert, Tabs } from '../components/ui'
import type { Contact } from '../types'

const typeLabel: Record<string, string> = { CUSTOMER: 'Cliente', SUPPLIER: 'Proveedor', BOTH: 'Ambos', OTHER: 'Otro' }

const blank = { contact_type: 'CUSTOMER', name: '', tax_id: '', address: '', municipality: '', province: '', phone: '', email: '', credit_days: '0', active: true }

export default function Contacts() {
  const companyId = useCompanyId()
  const { data, loading, reload } = useApi<{ results: Contact[] } | Contact[]>(companyId ? `/contacts/?company=${companyId}` : null, [companyId])
  const contacts = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])
  const [q, setQ] = useState('')
  const [tab, setTab] = useState('ALL')
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Contact | null>(null)
  const [form, setForm] = useState<any>(blank)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const filtered = contacts.filter((c) => {
    const matchQ = !q || c.name.toLowerCase().includes(q.toLowerCase()) || (c.tax_id ?? '').includes(q)
    const matchT = tab === 'ALL' || c.contact_type === tab || c.contact_type === 'BOTH'
    return matchQ && matchT
  })

  function startNew() { setEditing(null); setForm(blank); setError(''); setOpen(true) }
  function startEdit(c: Contact) {
    setEditing(c)
    setForm({ ...c, credit_days: String(c.credit_days ?? 0) })
    setError(''); setOpen(true)
  }

  async function save(e: FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      const payload = { ...form, company: companyId, credit_days: Number(form.credit_days || 0) }
      if (editing) await api(`/contacts/${editing.id}/`, { method: 'PATCH', body: JSON.stringify(payload) })
      else await api('/contacts/', { method: 'POST', body: JSON.stringify(payload) })
      setOpen(false); reload()
    } catch (e: any) { setError(e.message) } finally { setSaving(false) }
  }

  if (loading) return <Spinner />

  return (
    <div>
      <PageHeader title="Clientes y proveedores" subtitle="Terceros vinculados a facturas, cobros y pagos"
        actions={<CanWrite><Button onClick={startNew}><Plus size={16} /> Nuevo tercero</Button></CanWrite>} />
      <Card>
        <div className="flex flex-col gap-3 border-b border-slate-100 dark:border-slate-800 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative max-w-sm flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input placeholder="Buscar por nombre o NIT…" className="pl-9" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <Tabs value={tab} onChange={setTab} tabs={[
            { id: 'ALL', label: 'Todos', count: contacts.length },
            { id: 'CUSTOMER', label: 'Clientes' }, { id: 'SUPPLIER', label: 'Proveedores' },
          ]} />
        </div>
        {filtered.length === 0 ? <EmptyState title="Sin terceros" description="Registre clientes y proveedores para facturar." action={<Button onClick={startNew}><Plus size={16} /> Nuevo tercero</Button>} /> : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Tercero</th><th>Tipo</th><th>NIT/CI</th><th>Contacto</th><th>Crédito</th><th>Estado</th><th></th></tr></thead>
              <tbody>
                {filtered.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400"><Users size={16} /></div>
                        <div><p className="font-semibold text-slate-900 dark:text-slate-100">{c.name}</p><p className="text-xs text-slate-400">{c.province || '—'}</p></div>
                      </div>
                    </td>
                    <td><Badge tone={c.contact_type === 'CUSTOMER' ? 'blue' : c.contact_type === 'SUPPLIER' ? 'amber' : 'violet'}>{typeLabel[c.contact_type]}</Badge></td>
                    <td className="text-slate-500 dark:text-slate-400">{c.tax_id || '—'}</td>
                    <td className="text-slate-500 dark:text-slate-400"><p>{c.phone || '—'}</p><p className="text-xs">{c.email}</p></td>
                    <td className="text-slate-500 dark:text-slate-400">{c.credit_days} días</td>
                    <td>{c.active ? <Badge tone="green">Activo</Badge> : <Badge>Inactivo</Badge>}</td>
                    <td><button onClick={() => startEdit(c)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200"><Pencil size={16} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title={editing ? 'Editar tercero' : 'Nuevo tercero'} wide>
        <form onSubmit={save} className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Nombre / Razón social" className="sm:col-span-2"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Tipo">
              <Select value={form.contact_type} onChange={(e) => setForm({ ...form, contact_type: e.target.value })}>
                <option value="CUSTOMER">Cliente</option><option value="SUPPLIER">Proveedor</option>
                <option value="BOTH">Cliente y proveedor</option><option value="OTHER">Otro</option>
              </Select>
            </Field>
            <Field label="NIT / CI"><Input value={form.tax_id} onChange={(e) => setForm({ ...form, tax_id: e.target.value })} /></Field>
            <Field label="Teléfono"><Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
            <Field label="Correo"><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
            <Field label="Municipio"><Input value={form.municipality} onChange={(e) => setForm({ ...form, municipality: e.target.value })} /></Field>
            <Field label="Provincia"><Input value={form.province} onChange={(e) => setForm({ ...form, province: e.target.value })} /></Field>
            <Field label="Días de crédito"><Input type="number" min="0" value={form.credit_days} onChange={(e) => setForm({ ...form, credit_days: e.target.value })} /></Field>
            <Field label="Dirección" className="sm:col-span-2"><Input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} /></Field>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} className="rounded border-slate-300" /> Activo
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={saving}>{editing ? 'Guardar cambios' : 'Crear tercero'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
