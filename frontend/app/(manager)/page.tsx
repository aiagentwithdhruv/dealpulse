'use client'

import { useEffect } from 'react'
import {
  Users,
  Phone,
  AlertTriangle,
  TrendingUp,
  DollarSign,
  Activity,
} from 'lucide-react'
import { useAnalytics } from '../../hooks/useAnalytics'
import { useDeals } from '../../hooks/useDeals'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardTitle } from '../../components/ui/Card'
import { DealCard } from '../../components/deals/DealCard'
import { EmptyState } from '../../components/ui/EmptyState'
import { PageSpinner } from '../../components/ui/Spinner'
import { formatCurrency, formatPercent } from '../../lib/utils'

export default function ManagerDashboardPage() {
  const { dashboard, isLoading: analyticsLoading, fetchDashboard } = useAnalytics()
  const { deals: atRiskDeals, isLoading: dealsLoading, fetchDeals } = useDeals()

  useEffect(() => {
    fetchDashboard('30d')
    fetchDeals({ at_risk: true, limit: 6 })
  }, [])

  if (analyticsLoading && !dashboard) return <PageSpinner />

  const d = dashboard

  return (
    <div className="p-5 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Manager Overview</h1>
        <p className="text-sm text-text-muted mt-0.5">Last 30 days</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Calls"
          value={d?.calls.total_calls ?? '—'}
          icon={<Phone size={18} />}
          loading={analyticsLoading}
        />
        <MetricCard
          title="Win Rate"
          value={d ? formatPercent(d.performance.win_rate) : '—'}
          icon={<TrendingUp size={18} />}
          iconColor="text-success"
          loading={analyticsLoading}
        />
        <MetricCard
          title="At-Risk Deals"
          value={d?.pipeline.at_risk_count ?? '—'}
          icon={<AlertTriangle size={18} />}
          iconColor="text-warning"
          loading={analyticsLoading}
        />
        <MetricCard
          title="Pipeline Value"
          value={d ? formatCurrency(d.pipeline.total_value, 'USD', 'compact') : '—'}
          icon={<DollarSign size={18} />}
          iconColor="text-brand"
          loading={analyticsLoading}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Pipeline Health */}
        {d && (
          <Card header={<CardTitle>Pipeline Health</CardTitle>}>
            <div className="space-y-3">
              {Object.entries(d.pipeline.deals_by_stage).map(([stage, count]) =>
                count > 0 ? (
                  <div key={stage} className="flex items-center justify-between">
                    <span className="text-sm capitalize text-text-primary">
                      {stage.replace(/_/g, ' ')}
                    </span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-brand rounded-full"
                          style={{
                            width: `${Math.min(100, (count / d.pipeline.total_deals) * 100)}%`,
                          }}
                        />
                      </div>
                      <span className="text-sm font-semibold text-text-primary w-5 text-right">
                        {count}
                      </span>
                    </div>
                  </div>
                ) : null
              )}
            </div>
          </Card>
        )}

        {/* At-Risk Deals */}
        <Card header={<CardTitle>At-Risk Deals ({atRiskDeals.length})</CardTitle>}>
          {dealsLoading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-20 bg-bg rounded-lg animate-pulse" />
              ))}
            </div>
          ) : atRiskDeals.length === 0 ? (
            <EmptyState
              icon={<Activity size={20} />}
              title="No at-risk deals"
              description="All deals are on track"
            />
          ) : (
            <div className="space-y-2">
              {atRiskDeals.map((deal) => (
                <DealCard key={deal.id} deal={deal} />
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Performance Summary */}
      {d && (
        <Card header={<CardTitle>Performance Summary</CardTitle>}>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: 'Avg Deal Cycle', value: `${d.performance.avg_deal_cycle_days} days` },
              { label: 'Objection Resolution', value: formatPercent(d.performance.objection_resolution_rate) },
              { label: 'Suggestion Acceptance', value: formatPercent(d.calls.suggestion_acceptance_rate) },
              { label: 'Avg Deal Score', value: `${d.scores.avg_deal_score}/100` },
            ].map((m) => (
              <div key={m.label} className="p-3 bg-bg rounded-lg">
                <p className="text-xs text-text-muted">{m.label}</p>
                <p className="text-lg font-bold text-text-primary mt-0.5">{m.value}</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
