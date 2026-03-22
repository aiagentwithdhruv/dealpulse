'use client'

import { useEffect, useState } from 'react'
import { Lightbulb, AlertTriangle } from 'lucide-react'
import { objectionsService } from '../../../services/objections'
import { Card, CardTitle } from '../../../components/ui/Card'
import { EmptyState } from '../../../components/ui/EmptyState'
import { PageSpinner } from '../../../components/ui/Spinner'
import { ObjectionBadge } from '../../../components/objections/ObjectionBadge'
import { formatPercent } from '../../../lib/utils'
import { OBJECTION_TYPE_LABELS } from '../../../lib/constants'
import type { ObjectionStats, ObjectionTypeKey } from '../../../types'

export default function CoachingPage() {
  const [stats, setStats] = useState<ObjectionStats | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    objectionsService
      .getStats()
      .then((res) => setStats(res.data))
      .finally(() => setIsLoading(false))
  }, [])

  if (isLoading) return <PageSpinner />

  return (
    <div className="p-5 space-y-5">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Coaching Insights</h1>
        <p className="text-sm text-text-muted mt-0.5">
          Objection patterns and coaching effectiveness across the team
        </p>
      </div>

      {!stats ? (
        <EmptyState
          icon={<Lightbulb size={22} />}
          title="No coaching data yet"
          description="Coaching insights will appear after calls are analyzed"
        />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card padding="sm">
              <p className="text-xs text-text-muted">Total Objections</p>
              <p className="text-2xl font-bold text-text-primary mt-0.5">
                {stats.total_objections}
              </p>
            </Card>
            <Card padding="sm">
              <p className="text-xs text-text-muted">Resolution Rate</p>
              <p className="text-2xl font-bold text-success mt-0.5">
                {formatPercent(stats.resolution_rate)}
              </p>
            </Card>
            <Card padding="sm">
              <p className="text-xs text-text-muted">Most Common</p>
              <ObjectionBadge type={stats.most_common} className="mt-1" />
            </Card>
          </div>

          <Card header={<CardTitle>Objections by Type</CardTitle>}>
            <div className="space-y-4">
              {(Object.entries(stats.by_type) as [ObjectionTypeKey, { count: number; resolution_rate: number }][])
                .sort(([, a], [, b]) => b.count - a.count)
                .map(([type, data]) => (
                  <div key={type} className="flex items-center gap-3">
                    <ObjectionBadge type={type} count={data.count} className="w-32 shrink-0" />
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs text-text-muted">Resolution rate</span>
                        <span
                          className="text-xs font-semibold"
                          style={{
                            color: data.resolution_rate >= 0.7 ? '#057642' : '#B45309',
                          }}
                        >
                          {formatPercent(data.resolution_rate)}
                        </span>
                      </div>
                      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all"
                          style={{
                            width: `${data.resolution_rate * 100}%`,
                            backgroundColor: data.resolution_rate >= 0.7 ? '#057642' : '#B45309',
                          }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </Card>
        </>
      )}
    </div>
  )
}
