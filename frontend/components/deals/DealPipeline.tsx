'use client'

import { cn, formatCurrency } from '../../lib/utils'
import { getDealStageLabel } from '../../lib/utils'
import { DEAL_STAGE_ORDER } from '../../lib/constants'
import { DealCard } from './DealCard'
import { EmptyState } from '../ui/EmptyState'
import { Briefcase } from 'lucide-react'
import type { Deal, DealStage } from '../../types'

interface DealPipelineProps {
  deals: Deal[]
  className?: string
}

const stageColors: Record<DealStage, string> = {
  prospecting: 'border-gray-300',
  qualification: 'border-blue-300',
  discovery: 'border-blue-400',
  demo: 'border-brand',
  proposal: 'border-warning',
  negotiation: 'border-orange-400',
  closed_won: 'border-success',
  closed_lost: 'border-error',
}

const stageHeaderColors: Record<DealStage, string> = {
  prospecting: 'bg-gray-50 text-gray-600',
  qualification: 'bg-blue-50 text-blue-700',
  discovery: 'bg-blue-50 text-blue-700',
  demo: 'bg-brand/10 text-brand',
  proposal: 'bg-warning/10 text-warning',
  negotiation: 'bg-orange-50 text-orange-700',
  closed_won: 'bg-success/10 text-success',
  closed_lost: 'bg-error/10 text-error',
}

export function DealPipeline({ deals, className }: DealPipelineProps) {
  const dealsByStage = DEAL_STAGE_ORDER.reduce<Record<DealStage, Deal[]>>(
    (acc, stage) => {
      acc[stage] = deals.filter((d) => d.stage === stage)
      return acc
    },
    {} as Record<DealStage, Deal[]>,
  )

  return (
    <div className={cn('flex gap-3 overflow-x-auto pb-4', className)}>
      {DEAL_STAGE_ORDER.map((stage) => {
        const stageDeals = dealsByStage[stage]
        const totalValue = stageDeals.reduce((sum, d) => sum + d.value, 0)

        return (
          <div
            key={stage}
            className={cn(
              'flex-shrink-0 w-64 rounded-lg border-t-2',
              stageColors[stage],
              'bg-bg',
            )}
          >
            {/* Column Header */}
            <div className={cn('px-3 py-2.5 rounded-t-md', stageHeaderColors[stage])}>
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold">{getDealStageLabel(stage)}</span>
                <span className="text-xs font-medium opacity-70">
                  {stageDeals.length}
                </span>
              </div>
              {totalValue > 0 && (
                <p className="text-xs opacity-70 mt-0.5">
                  {formatCurrency(totalValue, 'USD', 'compact')}
                </p>
              )}
            </div>

            {/* Cards */}
            <div className="p-2 space-y-2 min-h-[100px]">
              {stageDeals.length === 0 ? (
                <div className="flex items-center justify-center h-16">
                  <span className="text-xs text-text-muted">No deals</span>
                </div>
              ) : (
                stageDeals.map((deal) => (
                  <DealCard key={deal.id} deal={deal} className="!rounded-md" />
                ))
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
