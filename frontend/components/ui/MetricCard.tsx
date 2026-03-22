import { type ReactNode } from 'react'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { cn } from '../../lib/utils'
import { Card } from './Card'

interface MetricCardProps {
  title: string
  value: string | number
  change?: number
  changeLabel?: string
  icon?: ReactNode
  iconColor?: string
  loading?: boolean
  className?: string
}

export function MetricCard({
  title,
  value,
  change,
  changeLabel,
  icon,
  iconColor = 'text-brand',
  loading = false,
  className,
}: MetricCardProps) {
  const isPositive = change !== undefined && change > 0
  const isNegative = change !== undefined && change < 0
  const isNeutral = change !== undefined && change === 0

  return (
    <Card className={cn('p-5', className)} padding="none">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <p className="text-xs font-medium text-text-muted uppercase tracking-wide truncate">
            {title}
          </p>
          {loading ? (
            <div className="mt-2 h-8 w-24 rounded bg-gray-100 animate-pulse" />
          ) : (
            <p className="mt-1 text-2xl font-bold text-text-primary leading-none">
              {value}
            </p>
          )}
          {change !== undefined && !loading && (
            <div
              className={cn(
                'mt-2 flex items-center gap-1 text-xs font-medium',
                isPositive && 'text-success',
                isNegative && 'text-error',
                isNeutral && 'text-text-muted',
              )}
            >
              {isPositive && <TrendingUp size={12} />}
              {isNegative && <TrendingDown size={12} />}
              {isNeutral && <Minus size={12} />}
              <span>
                {isPositive ? '+' : ''}
                {change}%{changeLabel ? ` ${changeLabel}` : ''}
              </span>
            </div>
          )}
        </div>
        {icon && (
          <div
            className={cn(
              'flex items-center justify-center w-10 h-10 rounded-lg bg-current/8 shrink-0',
              iconColor,
            )}
          >
            <span className={iconColor}>{icon}</span>
          </div>
        )}
      </div>
    </Card>
  )
}
