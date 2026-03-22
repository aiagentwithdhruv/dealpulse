'use client'

import { useEffect, useState } from 'react'
import { Users, Phone, DollarSign, Activity, Server } from 'lucide-react'
import { adminService } from '../../services/admin'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardTitle } from '../../components/ui/Card'
import { PageSpinner } from '../../components/ui/Spinner'
import { Badge } from '../../components/ui/Badge'
import { formatCurrency } from '../../lib/utils'

export default function AdminDashboardPage() {
  const [usage, setUsage] = useState<Record<string, unknown> | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    adminService
      .getUsage()
      .then((res) => setUsage(res.data))
      .finally(() => setIsLoading(false))
  }, [])

  if (isLoading) return <PageSpinner />

  return (
    <div className="p-5 space-y-5">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Admin Dashboard</h1>
        <p className="text-sm text-text-muted mt-0.5">System overview and usage metrics</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Active Users"
          value={usage?.active_users as number ?? '—'}
          icon={<Users size={18} />}
        />
        <MetricCard
          title="Calls This Month"
          value={usage?.calls_this_month as number ?? '—'}
          icon={<Phone size={18} />}
        />
        <MetricCard
          title="AI Cost (MTD)"
          value={usage?.ai_cost_usd ? `$${(usage.ai_cost_usd as number).toFixed(2)}` : '—'}
          icon={<DollarSign size={18} />}
          iconColor="text-warning"
        />
        <MetricCard
          title="Storage Used"
          value={usage?.storage_gb ? `${usage.storage_gb} GB` : '—'}
          icon={<Server size={18} />}
          iconColor="text-brand"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Card header={<CardTitle>System Health</CardTitle>}>
          <div className="space-y-2.5">
            {[
              { service: 'API Server', status: 'healthy' },
              { service: 'Database', status: 'healthy' },
              { service: 'Redis Cache', status: 'healthy' },
              { service: 'Deepgram STT', status: 'healthy' },
              { service: 'OpenAI API', status: 'healthy' },
              { service: 'AWS S3', status: 'healthy' },
            ].map((s) => (
              <div key={s.service} className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Activity size={13} className="text-text-muted" />
                  <span className="text-sm text-text-primary">{s.service}</span>
                </div>
                <Badge variant={s.status === 'healthy' ? 'success' : 'error'}>
                  {s.status}
                </Badge>
              </div>
            ))}
          </div>
        </Card>

        <Card header={<CardTitle>Plan Limits</CardTitle>}>
          {usage && (
            <div className="space-y-4">
              {[
                {
                  label: 'Users',
                  used: usage.active_users as number ?? 0,
                  limit: usage.max_users as number ?? 50,
                },
                {
                  label: 'Calls / Month',
                  used: usage.calls_this_month as number ?? 0,
                  limit: usage.max_calls_per_month as number ?? 1000,
                },
                {
                  label: 'Storage (GB)',
                  used: usage.storage_gb as number ?? 0,
                  limit: usage.storage_limit_gb as number ?? 100,
                },
              ].map((item) => {
                const pct = item.limit > 0 ? (item.used / item.limit) * 100 : 0
                return (
                  <div key={item.label}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-text-muted">{item.label}</span>
                      <span className="font-medium text-text-primary">
                        {item.used} / {item.limit}
                      </span>
                    </div>
                    <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{
                          width: `${Math.min(100, pct)}%`,
                          backgroundColor: pct > 80 ? '#B91C1C' : pct > 60 ? '#B45309' : '#0A66C2',
                        }}
                      />
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
