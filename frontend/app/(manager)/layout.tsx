import { AppLayout } from '../../components/layout/AppLayout'
import { RoleGuard } from '../../components/layout/RoleGuard'

export default function ManagerLayout({ children }: { children: React.ReactNode }) {
  return (
    <RoleGuard allowedRoles={['manager', 'admin']}>
      <AppLayout title="Manager">
        {children}
      </AppLayout>
    </RoleGuard>
  )
}
