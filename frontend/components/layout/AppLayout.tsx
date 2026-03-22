'use client'

import { type ReactNode } from 'react'
import { useRouter } from 'next/navigation'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { useAuth } from '../../hooks/useAuth'
import { PageSpinner } from '../ui/Spinner'
import { ROUTES } from '../../lib/constants'

interface AppLayoutProps {
  children: ReactNode
  title?: string
  notificationCount?: number
}

export function AppLayout({ children, title, notificationCount }: AppLayoutProps) {
  const { user, isLoading, logout } = useAuth()
  const router = useRouter()

  const handleLogout = async () => {
    await logout()
    router.replace(ROUTES.LOGIN)
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-bg flex items-center justify-center">
        <PageSpinner />
      </div>
    )
  }

  return (
    <div className="flex h-screen bg-bg overflow-hidden">
      <Sidebar user={user} onLogout={handleLogout} />
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <Header
          user={user}
          title={title}
          onLogout={handleLogout}
          notificationCount={notificationCount}
        />
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
