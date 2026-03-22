import { AlertCircle } from 'lucide-react'
import { cn, formatDuration, getObjectionTypeLabel } from '../../lib/utils'
import { ObjectionTypeBadge } from '../ui/Badge'
import { OBJECTION_TYPE_COLORS } from '../../lib/constants'
import type { Objection } from '../../types'

interface ObjectionAlertProps {
  objection: Objection
  compact?: boolean
  className?: string
}

export function ObjectionAlert({ objection, compact = false, className }: ObjectionAlertProps) {
  const color = OBJECTION_TYPE_COLORS[objection.type] ?? '#B91C1C'

  if (compact) {
    return (
      <div
        className={cn(
          'flex items-center gap-2 px-2 py-1.5 rounded-md border',
          className,
        )}
        style={{ borderColor: color + '30', backgroundColor: color + '08' }}
      >
        <AlertCircle size={12} style={{ color }} className="shrink-0" />
        <span className="text-xs text-text-primary truncate">{objection.text}</span>
        <ObjectionTypeBadge type={objection.type} />
        <span className="text-xs text-text-muted ml-auto shrink-0">
          {Math.round(objection.confidence * 100)}%
        </span>
      </div>
    )
  }

  return (
    <div
      className={cn(
        'p-3 rounded-lg border',
        className,
      )}
      style={{ borderColor: color + '40', backgroundColor: color + '08' }}
    >
      <div className="flex items-start gap-2">
        <AlertCircle size={15} style={{ color }} className="shrink-0 mt-0.5" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <ObjectionTypeBadge type={objection.type} />
            <span className="text-xs text-text-muted">
              at {formatDuration(objection.timestamp)}
            </span>
            <span className="text-xs font-medium" style={{ color }}>
              {Math.round(objection.confidence * 100)}% confidence
            </span>
          </div>
          <p className="text-sm text-text-primary leading-relaxed italic">
            &ldquo;{objection.text}&rdquo;
          </p>
        </div>
      </div>
    </div>
  )
}
