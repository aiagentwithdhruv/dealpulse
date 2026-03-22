import Link from 'next/link'
import { Building2, Calendar, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { cn, formatCurrency, formatDate, getScoreColor } from '../../lib/utils'
import { Card } from '../ui/Card'
import { DealStageBadge } from '../ui/Badge'
import { ScoreGauge } from '../ui/ScoreGauge'
import { ROUTES } from '../../lib/constants'
import type { Deal } from '../../types'

interface DealCardProps {
  deal: Deal
  className?: string
}

const TrendIcon = ({ trend }: { trend: Deal['score_trend'] }) => {
  if (trend === 'improving') return <TrendingUp size={12} className="text-success" />
  if (trend === 'declining') return <TrendingDown size={12} className="text-error" />
  return <Minus size={12} className="text-text-muted" />
}

export function DealCard({ deal, className }: DealCardProps) {
  return (
    <Link href={ROUTES.DEAL_DETAIL(deal.id)}>
      <Card
        className={cn(
          'p-4 hover:border-brand/40 hover:shadow-sm transition-all duration-150 cursor-pointer',
          className,
        )}
        padding="none"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-text-primary truncate">{deal.title}</p>
            <div className="flex items-center gap-1.5 mt-0.5">
              <Building2 size={11} className="text-text-muted shrink-0" />
              <span className="text-xs text-text-muted truncate">{deal.company_name}</span>
            </div>
          </div>
          {deal.current_score !== undefined && (
            <ScoreGauge score={deal.current_score} size="sm" />
          )}
        </div>

        <div className="mt-3 flex items-center gap-2 flex-wrap">
          <DealStageBadge stage={deal.stage} />
          <span className="text-sm font-semibold text-text-primary">
            {formatCurrency(deal.value, deal.currency, 'compact')}
          </span>
          {deal.score_trend && (
            <span className="flex items-center gap-0.5 text-xs text-text-muted">
              <TrendIcon trend={deal.score_trend} />
              {deal.score_trend}
            </span>
          )}
        </div>

        {deal.expected_close_date && (
          <div className="flex items-center gap-1 mt-2">
            <Calendar size={11} className="text-text-muted" />
            <span className="text-xs text-text-muted">
              Close: {formatDate(deal.expected_close_date, 'MMM d')}
            </span>
          </div>
        )}
      </Card>
    </Link>
  )
}
