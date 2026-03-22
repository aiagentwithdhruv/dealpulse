import { Trophy } from 'lucide-react'
import { cn, formatCurrency, formatPercent, getScoreColor } from '../../lib/utils'
import { Avatar } from '../ui/Avatar'
import { EmptyState } from '../ui/EmptyState'
import type { RepPerformance } from '../../types'

interface RepLeaderboardProps {
  reps: RepPerformance[]
  className?: string
}

export function RepLeaderboard({ reps, className }: RepLeaderboardProps) {
  const sorted = [...reps].sort((a, b) => b.win_rate - a.win_rate)

  if (reps.length === 0) {
    return (
      <EmptyState
        icon={<Trophy size={20} />}
        title="No performance data yet"
        description="Rep performance will appear here as calls are made"
      />
    )
  }

  return (
    <div className={cn('divide-y divide-border', className)}>
      <div className="grid grid-cols-[auto_1fr_repeat(4,auto)] gap-x-4 px-4 py-2 text-xs font-semibold text-text-muted uppercase tracking-wide">
        <span>#</span>
        <span>Rep</span>
        <span className="text-right">Win Rate</span>
        <span className="text-right">Calls</span>
        <span className="text-right">Avg Score</span>
        <span className="text-right">Pipeline</span>
      </div>

      {sorted.map((rep, idx) => (
        <div
          key={rep.rep_id}
          className="grid grid-cols-[auto_1fr_repeat(4,auto)] gap-x-4 items-center px-4 py-3 hover:bg-bg transition-colors duration-fast"
        >
          <div className="flex items-center justify-center w-6">
            {idx === 0 ? (
              <Trophy size={14} className="text-yellow-500" />
            ) : (
              <span className="text-sm font-bold text-text-muted">{idx + 1}</span>
            )}
          </div>

          <div className="flex items-center gap-2 min-w-0">
            <Avatar name={rep.rep_name} imageUrl={rep.avatar_url} size="sm" />
            <div className="min-w-0">
              <p className="text-sm font-semibold text-text-primary truncate">{rep.rep_name}</p>
              {rep.team_name && (
                <p className="text-xs text-text-muted truncate">{rep.team_name}</p>
              )}
            </div>
          </div>

          <div className="text-right">
            <span
              className="text-sm font-bold"
              style={{ color: getScoreColor(rep.win_rate * 100) }}
            >
              {formatPercent(rep.win_rate)}
            </span>
          </div>

          <div className="text-right">
            <span className="text-sm text-text-primary">{rep.calls_made}</span>
          </div>

          <div className="text-right">
            <span
              className="text-sm font-semibold"
              style={{ color: getScoreColor(rep.avg_deal_score) }}
            >
              {Math.round(rep.avg_deal_score)}
            </span>
          </div>

          <div className="text-right">
            <span className="text-sm text-text-primary">
              {formatCurrency(rep.pipeline_value, 'USD', 'compact')}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}
