'use client'

import { useEffect, useState } from 'react'
import { Database, DollarSign, Phone, Users } from 'lucide-react'
import { adminService } from '../../../services/admin'
import { MetricCard } from '../../../components/ui/MetricCard'
import { Card, CardTitle } from '../../../components/ui/Card'
import { PageSpinner } from '../../../components/ui/Spinner'
import { formatCurrency } from '../../../lib/utils'

export default function UsagePage() {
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
        <h1 className="text-xl font-bold text-text-primary">Usage & Billing</h1>
        <p className="text-sm text-text-muted mt-0.5">Current billing period usage</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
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
          icon={<Database size={18} />}
          iconColor="text-brand"
        />
        <MetricCard
          title="Active Users"
          value={usage?.active_users as number ?? '—'}
          icon={<Users size={18} />}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5 max-w-3xl">
        <Card header={<CardTitle>AI Cost Breakdown</CardTitle>}>
          <div className="space-y-3">
            {[
              { label: 'Deepgram STT', cost: (usage?.deepgram_cost_usd as number) ?? 0, color: '#0A66C2' },
              { label: 'Claude Haiku (Objections)', cost: (usage?.haiku_cost_usd as number) ?? 0, color: '#7C3AED' },
              { label: 'GPT-4o (Coaching)', cost: (usage?.openai_cost_usd as number) ?? 0, color: '#0EA5E9' },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span
                    className="w-2 h-2 rounded-full"
                    style={{ backgroundColor: item.color }}
                  />
                  <span className="text-sm text-text-primary">{item.label}</span>
                </div>
                <span className="text-sm font-semibold text-text-primary">
                  {formatCurrency(item.cost)}
                </span>
              </div>
            ))}
            <div className="pt-2 border-t border-border flex items-center justify-between">
              <span className="text-sm font-semibold text-text-primary">Total</span>
              <span className="text-sm font-bold text-text-primary">
                {formatCurrency((usage?.ai_cost_usd as number) ?? 0)}
              </span>
            </div>
          </div>
        </Card>

        <Card header={<CardTitle>Cost Per Call</CardTitle>}>
          <div className="flex items-center justify-center h-32">
            <div className="text-center">
              <p className="text-4xl font-bold text-brand">
                ${(usage?.avg_cost_per_call as number ?? 0).toFixed(2)}
              </p>
              <p className="text-sm text-text-muted mt-1">average per call</p>
              <p className="text-xs text-text-muted mt-0.5">
                Target: &lt;$0.80/call
              </p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}
