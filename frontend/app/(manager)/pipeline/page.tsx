'use client'

import { useEffect, useState } from 'react'
import { TrendingUp, DollarSign, AlertTriangle } from 'lucide-react'
import { useAnalytics } from '../../../hooks/useAnalytics'
import { useDeals } from '../../../hooks/useDeals'
import { Card, CardTitle } from '../../../components/ui/Card'
import { MetricCard } from '../../../components/ui/MetricCard'
import { PipelineChart } from '../../../components/analytics/PipelineChart'
import { ForecastChart } from '../../../components/analytics/ForecastChart'
import { Select } from '../../../components/ui/Select'
import { PageSpinner } from '../../../components/ui/Spinner'
import { EmptyState } from '../../../components/ui/EmptyState'
import { formatCurrency } from '../../../lib/utils'

const PERIOD_OPTIONS = [
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
  { value: '90d', label: 'Last 90 days' },
]

export default function PipelinePage() {
  const { dashboard, pipelineAnalytics, isLoading, fetchDashboard, fetchPipelineAnalytics } = useAnalytics()
  const { forecast, fetchForecast } = useDeals()
  const [period, setPeriod] = useState('30d')

  useEffect(() => {
    fetchDashboard(period)
    fetchPipelineAnalytics(period)
    fetchForecast()
  }, [period])

  if (isLoading && !dashboard) return <PageSpinner />

  const d = dashboard

  return (
    <div className="p-5 space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">Pipeline Analytics</h1>
        <Select
          options={PERIOD_OPTIONS}
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          className="w-40 h-9"
        />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Total Pipeline" value={d ? formatCurrency(d.pipeline.total_value, 'USD', 'compact') : '—'} icon={<DollarSign size={18} />} iconColor="text-brand" loading={isLoading} />
        <MetricCard title="Weighted Value" value={d ? formatCurrency(d.pipeline.weighted_value, 'USD', 'compact') : '—'} icon={<TrendingUp size={18} />} loading={isLoading} />
        <MetricCard title="Total Deals" value={d?.pipeline.total_deals ?? '—'} icon={<TrendingUp size={18} />} loading={isLoading} />
        <MetricCard title="At-Risk" value={d?.pipeline.at_risk_count ?? '—'} icon={<AlertTriangle size={18} />} iconColor="text-warning" loading={isLoading} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Pipeline by Stage */}
        <Card header={<CardTitle>Deals by Stage</CardTitle>}>
          {d?.pipeline ? (
            <PipelineChart pipeline={d.pipeline as Parameters<typeof PipelineChart>[0]['pipeline']} />
          ) : (
            <EmptyState icon={<TrendingUp size={20} />} title="No pipeline data" description="Pipeline data will appear here" />
          )}
        </Card>

        {/* Revenue Forecast */}
        <Card header={<CardTitle>Revenue Forecast</CardTitle>}>
          {forecast ? (
            <>
              <div className="flex gap-4 mb-3 text-xs">
                <div>
                  <span className="text-text-muted">Expected: </span>
                  <span className="font-semibold text-brand">{formatCurrency(forecast.expected_revenue, 'USD', 'compact')}</span>
                </div>
                <div>
                  <span className="text-text-muted">Best case: </span>
                  <span className="font-semibold text-success">{formatCurrency(forecast.best_case, 'USD', 'compact')}</span>
                </div>
                <div>
                  <span className="text-text-muted">Worst case: </span>
                  <span className="font-semibold text-error">{formatCurrency(forecast.worst_case, 'USD', 'compact')}</span>
                </div>
              </div>
              <ForecastChart forecast={forecast} />
            </>
          ) : (
            <EmptyState icon={<DollarSign size={20} />} title="No forecast data" description="Forecast will appear here" />
          )}
        </Card>
      </div>
    </div>
  )
}
