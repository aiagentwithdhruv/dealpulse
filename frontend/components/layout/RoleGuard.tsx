'use client'

import { useEffect, type ReactNode } from 'react'
import { useRouter } from 'next/navigation'
import { ShieldOff } from 'lucide-react'
import { useAuth } from '../../hooks/useAuth'
import { PageSpinner } from '../ui/Spinner'
import { Button } from '../ui/Button'
import type { UserRole } from '../../types'
import { ROUTES } from '../../lib/constants'

interface RoleGuardProps {
  children: ReactNode
  allowedRoles: UserRole[]
}

export function RoleGuard({ children, allowedRoles }: RoleGuardProps) {
  const { user, isAuthenticated, isLoading } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace(ROUTES.LOGIN)
    }
  }, [isLoading, isAuthenticated, router])

  if (isLoading) {
    return <PageSpinner />
  }

  if (!isAuthenticated || !user) {
    return null
  }

  if (!allowedRoles.includes(user.role)) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="w-16 h-16 rounded-full bg-error/10 flex items-center justify-center">
          <ShieldOff size={28} className="text-error" />
        </div>
        <div className="text-center">
          <h2 className="text-lg font-semibold text-text-primary">Access Restricted</h2>
          <p className="text-sm text-text-muted mt-1">
            You don&apos;t have permission to view this page.
          </p>
          <p className="text-xs text-text-muted mt-0.5">
            Required role: {allowedRoles.join(' or ')}. Your role: {user.role}
          </p>
        </div>
        <Button onClick={() => router.back()} variant="secondary">
          Go Back
        </Button>
      </div>
    )
  }

  return <>{children}</>
}
