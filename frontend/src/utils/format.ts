export const money = (value: string | number | null | undefined, currency = 'CUP') => {
  const n = Number(value ?? 0)
  return new Intl.NumberFormat('es-CU', {
    style: 'currency', currency: currency === 'MLC' ? 'CUP' : currency, maximumFractionDigits: 2,
  }).format(Number.isFinite(n) ? n : 0)
}

export const number = (value: string | number | null | undefined, digits = 2) => {
  const n = Number(value ?? 0)
  return new Intl.NumberFormat('es-CU', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(Number.isFinite(n) ? n : 0)
}

export const date = (value?: string | null) => {
  if (!value) return '—'
  return new Intl.DateTimeFormat('es-CU', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value + 'T00:00:00'))
}

export const today = () => new Date().toISOString().slice(0, 10)

export const monthName = (m: number) => {
  const names = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
  return names[m - 1] ?? ''
}

export const statusLabel: Record<string, string> = {
  DRAFT: 'Borrador', POSTED: 'Contabilizado', VOID: 'Anulado',
  ISSUED: 'Emitida', PAID: 'Pagada', PARTIAL: 'Parcial', APPROVED: 'Aprobada',
  ACTIVE: 'En uso', DISPOSED: 'Dado de baja', FULLY_DEPRECIATED: 'Depreciado',
}
