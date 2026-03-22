'use client'

import { useEffect } from 'react'
import { Users } from 'lucide-react'
import { useAnalytics } from '../../../hooks/useAnalytics'
import { Card, CardTitle } from '../../../components/ui/Card'
import { RepLeaderboard } from '../../../components/analytics/RepLeaderboard'
import { MetricCard } from '../../../components/ui/MetricCard'
import { Select } from '../../../components/ui/Select'
import { PageSpinner } from '../../../components/ui/Spinner'
import { EmptyState } from '../../../components/ui/EmptyState'
import { formatPercent } from '../../../lib/utils'
import { useState } from 'react'

const PERIOD_OPTIONS = [
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
  { value: '90d', label: 'Last 90 days' },
]

export default function TeamPage() {
  const { repPerformance, isLoading, fetchRepAnalytics } = useAnalytics()
  const [period, setPeriod] = useState('30d')

  useEffect(() => {
    fetchRepAnalytics()
  }, [period])

  if (isLoading && repPerformance.length === 0) return <PageSpinner />

  const totalCalls = repPerformance.reduce((sum, r) => sum + r.calls_made, 0)
  const avgWinRate = repPerformance.length > 0
    ? repPerformance.reduce((sum, r) => sum + r.win_rate, 0) / repPerformance.length
    : 0
  const avgScore = repPerformance.length > 0
    ? repPerformance.reduce((sum, r) => sum + r.avg_deal_score, 0) / repPerformance.length
    : 0

  return (
    <div className="p-5 space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">Team Performance</h1>
        <Select
          options={PERIOD_OPTIONS}
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          className="w-40 h-9"
        />
      </div>

      <div className="grid grid-cols-3 gap-4">
        <MetricCard title="Total Calls" value={totalCalls} icon={<Users size={18} />} />
        <MetricCard title="Avg Win Rate" value={formatPercent(avgWinRate)} icon={<Users size={18} />} iconColor="text-success" />
        <MetricCard title="Avg Deal Score" value={Math.round(avgScore)} icon={<Users size={18} />} iconColor="text-brand" />
      </div>

      <Card header={<CardTitle>Rep Leaderboard</CardTitle>}>
        {repPerformance.length === 0 ? (
          <EmptyState
            icon={<Users size={22} />}
            title="No rep data"
            description="Rep performance will appear here after calls are made"
          />
        ) : (
          <RepLeaderboard reps={repPerformance} />
        )}
      </Card>
    </div>
  )
}
