import { cn, getScoreColor, getScoreLabel } from '../../lib/utils'

interface ScoreGaugeProps {
  score: number
  size?: 'sm' | 'md' | 'lg'
  showLabel?: boolean
  showTrend?: 'improving' | 'declining' | 'stable'
  className?: string
}

const sizeConfig = {
  sm: { radius: 20, stroke: 4, size: 48, fontSize: 'text-xs' },
  md: { radius: 28, stroke: 5, size: 68, fontSize: 'text-sm' },
  lg: { radius: 40, stroke: 6, size: 96, fontSize: 'text-lg' },
}

export function ScoreGauge({
  score,
  size = 'md',
  showLabel = false,
  className,
}: ScoreGaugeProps) {
  const config = sizeConfig[size]
  const circumference = 2 * Math.PI * config.radius
  const offset = circumference - (score / 100) * circumference
  const color = getScoreColor(score)
  const label = getScoreLabel(score)

  return (
    <div className={cn('flex flex-col items-center gap-1', className)}>
      <div className="relative" style={{ width: config.size, height: config.size }}>
        <svg
          width={config.size}
          height={config.size}
          viewBox={`0 0 ${config.size} ${config.size}`}
          className="-rotate-90"
        >
          <circle
            cx={config.size / 2}
            cy={config.size / 2}
            r={config.radius}
            fill="none"
            stroke="#E5E7EB"
            strokeWidth={config.stroke}
          />
          <circle
            cx={config.size / 2}
            cy={config.size / 2}
            r={config.radius}
            fill="none"
            stroke={color}
            strokeWidth={config.stroke}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 0.5s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span
            className={cn('font-bold leading-none', config.fontSize)}
            style={{ color }}
          >
            {Math.round(score)}
          </span>
        </div>
      </div>
      {showLabel && (
        <span className="text-xs text-text-muted">{label}</span>
      )}
    </div>
  )
}

interface ScoreBarProps {
  score: number
  label?: string
  showValue?: boolean
  className?: string
}

export function ScoreBar({ score, label, showValue = true, className }: ScoreBarProps) {
  const color = getScoreColor(score)

  return (
    <div className={cn('flex flex-col gap-1', className)}>
      {(label || showValue) && (
        <div className="flex justify-between items-center">
          {label && <span className="text-xs text-text-muted">{label}</span>}
          {showValue && (
            <span className="text-xs font-semibold" style={{ color }}>
              {Math.round(score)}
            </span>
          )}
        </div>
      )}
      <div className="h-1.5 rounded-full bg-gray-100 overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${score}%`, backgroundColor: color }}
        />
      </div>
    </div>
  )
}
