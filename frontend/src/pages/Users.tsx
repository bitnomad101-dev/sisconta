import { FormEvent, useMemo, useState } from 'react'
import { Plus, Shield, KeyRound, UserX, UserCheck } from 'lucide-react'
import { api } from '../api/client'
import { useCompanyId } from '../hooks/useAuth'
import { useApi } from '../hooks/useApi'
import { PageHeader, Card, CardHeader, Button, Input, Select, Field, Modal, Badge, Alert, Spinner, EmptyState } from '../components/ui'

interface ManagedUser {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_active: boolean
  is_superuser: boolean
  role: 'admin' | 'accountant' | 'viewer' | null
}

const roleLabel: Record<string, string> = { admin: 'Administrador', accountant: 'Contador', viewer: 'Consulta' }
const roleTone = (r: string | null) => r === 'admin' ? 'blue' : r === 'accountant' ? 'green' : 'gray'

export default function UsersPage() {
  const companyId = useCompanyId()
  const { data, loading, error, reload } = useApi<{ results: ManagedUser[] } | ManagedUser[]>(
    companyId ? `/auth/users/?company=${companyId}` : null, [companyId])
  const users = useMemo(() => Array.isArray(data) ? data : data?.results ?? [], [data])

  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [form, setForm] = useState({ username: '', email: '', first_name: '', last_name: '', password: '', role: 'viewer' })

  const [pwUser, setPwUser] = useState<ManagedUser | null>(null)
  const [pw, setPw] = useState('')
  const [pwError, setPwError] = useState('')

  async function createUser(e: FormEvent) {
    e.preventDefault()
    if (!companyId) return
    setSaving(true); setFormError('')
    try {
      await api('/auth/users/', { method: 'POST', body: JSON.stringify({ ...form, company: companyId }) })
      setOpen(false)
      setForm({ username: '', email: '', first_name: '', last_name: '', password: '', role: 'viewer' })
      reload()
    } catch (err: any) { setFormError(err.message) } finally { setSaving(false) }
  }

  async function changeRole(user: ManagedUser, role: string) {
    try {
      await api(`/auth/users/${user.id}/?company=${companyId}`, { method: 'PATCH', body: JSON.stringify({ role }) })
      reload()
    } catch (err: any) { alert(err.message) }
  }

  async function toggleActive(user: ManagedUser) {
    try {
      await api(`/auth/users/${user.id}/?company=${companyId}`, { method: 'PATCH', body: JSON.stringify({ is_active: !user.is_active }) })
      reload()
    } catch (err: any) { alert(err.message) }
  }

  async function resetPassword(e: FormEvent) {
    e.preventDefault()
    if (!pwUser || !companyId) return
    setSaving(true); setPwError('')
    try {
      await api(`/auth/users/${pwUser.id}/reset-password/?company=${companyId}`, { method: 'POST', body: JSON.stringify({ new_password: pw }) })
      setPwUser(null); setPw('')
    } catch (err: any) { setPwError(err.message) } finally { setSaving(false) }
  }

  return (
    <div>
      <PageHeader title="Usuarios y roles" subtitle="Controla quién accede a la empresa y con qué permisos"
        actions={<Button onClick={() => setOpen(true)}><Plus size={16} /> Nuevo usuario</Button>} />

      {error && <div className="mb-4"><Alert tone="red">{error}</Alert></div>}
      <Card>
        <CardHeader title="Usuarios con acceso" subtitle="Los roles aplican a la empresa seleccionada" />
        {loading ? <div className="p-8"><Spinner /></div> : users.length === 0 ? <EmptyState title="Sin usuarios" description="Crea el primer usuario para esta empresa." /> : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 dark:bg-slate-950 text-left text-slate-500 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3 font-medium">Usuario</th>
                  <th className="px-4 py-3 font-medium">Nombre</th>
                  <th className="px-4 py-3 font-medium">Rol</th>
                  <th className="px-4 py-3 font-medium">Estado</th>
                  <th className="px-4 py-3 font-medium text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800 dark:text-slate-100">{u.username}</div>
                      <div className="text-xs text-slate-400">{u.email || '—'}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{[u.first_name, u.last_name].filter(Boolean).join(' ') || '—'}</td>
                    <td className="px-4 py-3">
                      <select className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 py-1.5 text-xs"
                        value={u.role ?? 'viewer'} onChange={(e) => changeRole(u, e.target.value)}>
                        <option value="admin">Administrador</option>
                        <option value="accountant">Contador</option>
                        <option value="viewer">Consulta</option>
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={u.is_active ? 'green' : 'slate'}>{u.is_active ? 'Activo' : 'Inactivo'}</Badge>
                       {u.is_superuser && <Badge tone="blue">Superusuario</Badge>}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <button className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200" title="Restablecer contraseña" onClick={() => { setPwUser(u); setPw(''); setPwError('') }}><KeyRound size={15} /></button>
                        <button className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200" title={u.is_active ? 'Desactivar' : 'Activar'} onClick={() => toggleActive(u)}>
                          {u.is_active ? <UserX size={15} /> : <UserCheck size={15} />}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <Card className="p-4"><div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100"><Shield size={16} className="text-blue-600"/>Administrador</div><p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Acceso total: usuarios, configuración y todos los módulos.</p></Card>
        <Card className="p-4"><div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100"><Shield size={16} className="text-emerald-600"/>Contador</div><p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Registra y consulta operaciones contables. No gestiona usuarios.</p></Card>
        <Card className="p-4"><div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100"><Shield size={16} className="text-slate-500 dark:text-slate-400"/>Consulta</div><p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Solo lectura: puede ver información, sin crear ni modificar.</p></Card>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Nuevo usuario">
        <form onSubmit={createUser} className="space-y-4">
          {formError && <Alert tone="red">{formError}</Alert>}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Usuario *"><Input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required /></Field>
            <Field label="Rol *">
              <Select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                <option value="admin">Administrador</option>
                <option value="accountant">Contador</option>
                <option value="viewer">Consulta</option>
              </Select>
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Nombre"><Input value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></Field>
            <Field label="Apellidos"><Input value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} /></Field>
          </div>
          <Field label="Correo"><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Contraseña *"><Input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required minLength={8} /></Field>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" disabled={saving}>{saving ? 'Guardando...' : 'Crear usuario'}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={!!pwUser} onClose={() => setPwUser(null)} title={`Restablecer contraseña: ${pwUser?.username ?? ''}`}>
        <form onSubmit={resetPassword} className="space-y-4">
          {pwError && <Alert tone="red">{pwError}</Alert>}
          <Field label="Nueva contraseña *"><Input type="password" value={pw} onChange={(e) => setPw(e.target.value)} required minLength={8} /></Field>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setPwUser(null)}>Cancelar</Button>
            <Button type="submit" disabled={saving}>{saving ? 'Guardando...' : 'Actualizar'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
