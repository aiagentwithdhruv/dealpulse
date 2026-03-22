'use client'

import { useState, useEffect } from 'react'
import {
  Building2,
  Calendar,
  DollarSign,
  User,
  RefreshCw,
  Phone,
} from 'lucide-react'
import { formatCurrency, formatDate, formatRelativeDate } from '../../lib/utils'
import { Card, CardTitle } from '../ui/Card'
import { DealStageBadge } from '../ui/Badge'
import { ScoreGauge } from '../ui/ScoreGauge'
import { ScoreBar } from '../ui/ScoreGauge'
import { Button } from '../ui/Button'
import { PageSpinner } from '../ui/Spinner'
import { EmptyState } from '../ui/EmptyState'
import { CallCard } from '../calls/CallCard'
import { ScoreChart } from './ScoreChart'
import { dealsService } from '../../services/deals'
import type { Deal, DealScore, DealScoreHistory, DealTimelineEvent, Call } from '../../types'

interface DealDetailProps {
  deal: Deal
}

export function DealDetail({ deal }: DealDetailProps) {
  const [score, setScore] = useState<DealScore | null>(null)
  const [scoreHistory, setScoreHistory] = useState<DealScoreHistory[]>([])
  const [calls, setCalls] = useState<Call[]>([])
  const [timeline, setTimeline] = useState<DealTimelineEvent[]>([])
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      setIsLoading(true)
      try {
        const [scoreRes, historyRes, callsRes] = await Promise.all([
          dealsService.getScore(deal.id),
          dealsService.getScoreHistory(deal.id),
          dealsService.getCalls(deal.id),
        ])
        setScore(scoreRes.data)
        setScoreHistory(historyRes.data)
        setCalls(callsRes.data)
      } catch {
        // handled silently — partial data is ok
      } finally {
        setIsLoading(false)
      }
    }
    load()
  }, [deal.id])

  const handleRefreshScore = async () => {
    setIsRefreshing(true)
    try {
      const res = await dealsService.refreshScore(deal.id)
      setScore(res.data)
    } finally {
      setIsRefreshing(false)
    }
  }

  if (isLoading) return <PageSpinner />

  const factors = score?.factors
    ? Object.entries(score.factors).map(([key, val]) => ({
        label: key.replace(/_/g, ' '),
        score: val.score,
        weight: val.weight,
        signals: val.signals,
      }))
    : []

  return (
    <div className="space-y-5 p-5">
      {/* Header */}
      <div className="flex items-start gap-4">
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold text-text-primary">{deal.title}</h1>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            <DealStageBadge stage={deal.stage} />
            <div className="flex items-center gap-1 text-sm text-text-muted">
              <Building2 size={13} />
              {deal.company_name}
            </div>
          </div>
        </div>
        {score && (
          <div className="flex items-center gap-3 shrink-0">
            <ScoreGauge score={score.current_score} size="lg" showLabel />
            <Button
              variant="secondary"
              size="sm"
              icon={<RefreshCw size={13} />}
              loading={isRefreshing}
              onClick={handleRefreshScore}
            >
              Refresh
            </Button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Left Column */}
        <div className="lg:col-span-2 space-y-5">
          {/* Deal Info */}
          <Card>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-text-muted mb-0.5">Value</p>
                <div className="flex items-center gap-1.5">
                  <DollarSign size={14} className="text-success" />
                  <span className="text-base font-bold text-text-primary">
                    {formatCurrency(deal.value, deal.currency)}
                  </span>
                </div>
              </div>
              {deal.expected_close_date && (
                <div>
                  <p className="text-xs text-text-muted mb-0.5">Expected Close</p>
                  <div className="flex items-center gap-1.5">
                    <Calendar size={14} className="text-text-muted" />
                    <span className="text-sm text-text-primary">
                      {formatDate(deal.expected_close_date)}
                    </span>
                  </div>
                </div>
              )}
              {deal.owner_name && (
                <div>
                  <p className="text-xs text-text-muted mb-0.5">Owner</p>
                  <div className="flex items-center gap-1.5">
                    <User size={14} className="text-text-muted" />
                    <span className="text-sm text-text-primary">{deal.owner_name}</span>
                  </div>
                </div>
              )}
              <div>
                <p className="text-xs text-text-muted mb-0.5">Created</p>
                <span className="text-sm text-text-primary">
                  {formatRelativeDate(deal.created_at)}
                </span>
              </div>
            </div>
          </Card>

          {/* Score Trend */}
          {scoreHistory.length > 0 && (
            <Card header={<CardTitle>Score History</CardTitle>}>
              <ScoreChart history={scoreHistory} />
            </Card>
          )}

          {/* Calls */}
          <Card header={<CardTitle>Calls ({calls.length})</CardTitle>}>
            {calls.length === 0 ? (
              <EmptyState
                icon={<Phone size={20} />}
                title="No calls yet"
                description="Calls associated with this deal will appear here"
              />
            ) : (
              <div className="space-y-2">
                {calls.map((call) => (
                  <CallCard key={call.id} call={call} />
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* Right Column — Score Factors */}
        {score && factors.length > 0 && (
          <div className="space-y-5">
            <Card header={<CardTitle>Score Factors</CardTitle>}>
              <div className="space-y-4">
                {factors.map((f) => (
                  <div key={f.label}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-medium text-text-primary capitalize">
                        {f.label}
                      </span>
                      <span className="text-xs text-text-muted">
                        Weight: {Math.round(f.weight * 100)}%
                      </span>
                    </div>
                    <ScoreBar score={f.score} />
                    <ul className="mt-1.5 space-y-0.5">
                      {f.signals.map((signal, i) => (
                        <li key={i} className="text-xs text-text-muted flex items-start gap-1">
                          <span className="w-1 h-1 rounded-full bg-text-muted mt-1.5 shrink-0" />
                          {signal}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </Card>

            {score.risk_factors.length > 0 && (
              <Card>
                <div className="flex items-center gap-1.5 mb-3">
                  <span className="w-2 h-2 rounded-full bg-error" />
                  <CardTitle className="text-error text-sm">Risk Factors</CardTitle>
                </div>
                <ul className="space-y-1.5">
                  {score.risk_factors.map((risk, i) => (
                    <li key={i} className="text-sm text-text-primary flex items-start gap-1.5">
                      <span className="text-error mt-0.5">•</span>
                      {risk}
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
