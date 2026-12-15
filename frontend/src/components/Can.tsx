import { ReactNode } from 'react'
import { useAuth } from '../hooks/useAuth'

export function CanWrite({ children }: { children: ReactNode }) {
  const { canWrite } = useAuth()
  if (!canWrite) return null
  return <>{children}</>
}

export function CanAdmin({ children }: { children: ReactNode }) {
  const { isAdmin } = useAuth()
  if (!isAdmin) return null
  return <>{children}</>
}
