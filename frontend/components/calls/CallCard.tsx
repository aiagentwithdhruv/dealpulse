import Link from 'next/link'
import { Phone, Clock, Calendar, TrendingUp } from 'lucide-react'
import { cn, formatDate, formatDuration, getScoreColor } from '../../lib/utils'
import { Card } from '../ui/Card'
import { CallStatusBadge } from '../ui/Badge'
import { Avatar } from '../ui/Avatar'
import { ROUTES } from '../../lib/constants'
import type { Call } from '../../types'

interface CallCardProps {
  call: Call
  className?: string
}

export function CallCard({ call, className }: CallCardProps) {
  return (
    <Link href={ROUTES.CALL_DETAIL(call.id)}>
      <Card
        className={cn(
          'p-4 hover:border-brand/40 hover:shadow-sm transition-all duration-150 cursor-pointer',
          className,
        )}
        padding="none"
      >
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-9 h-9 rounded-full bg-brand/10 shrink-0">
            <Phone size={15} className="text-brand" />
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-sm font-semibold text-text-primary truncate">
                {call.deal_name ?? 'Unknown Deal'}
              </span>
              <CallStatusBadge status={call.status} />
            </div>
            <div className="flex items-center gap-3 mt-0.5 flex-wrap">
              {call.rep_name && (
                <div className="flex items-center gap-1">
                  <Avatar name={call.rep_name} size="xs" />
                  <span className="text-xs text-text-muted">{call.rep_name}</span>
                </div>
              )}
              {call.duration_seconds && (
                <span className="flex items-center gap-1 text-xs text-text-muted">
                  <Clock size={11} />
                  {formatDuration(call.duration_seconds)}
                </span>
              )}
              <span className="flex items-center gap-1 text-xs text-text-muted">
                <Calendar size={11} />
                {formatDate(call.created_at)}
              </span>
            </div>
          </div>

          {call.deal_score !== undefined && (
            <div className="text-right shrink-0">
              <div
                className="text-lg font-bold"
                style={{ color: getScoreColor(call.deal_score) }}
              >
                {call.deal_score}
              </div>
              <div className="flex items-center gap-0.5 text-xs text-text-muted justify-end">
                <TrendingUp size={10} />
                Score
              </div>
            </div>
          )}
        </div>
      </Card>
    </Link>
  )
}
