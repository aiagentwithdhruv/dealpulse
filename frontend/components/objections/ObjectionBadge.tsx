import { cn, getObjectionTypeLabel, getObjectionTypeColor } from '../../lib/utils'
import type { ObjectionTypeKey } from '../../types'

interface ObjectionBadgeProps {
  type: ObjectionTypeKey
  count?: number
  className?: string
}

export function ObjectionBadge({ type, count, className }: ObjectionBadgeProps) {
  const color = getObjectionTypeColor(type)
  const label = getObjectionTypeLabel(type)

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium',
        className,
      )}
      style={{ backgroundColor: color + '18', color }}
    >
      <span
        className="w-1.5 h-1.5 rounded-full shrink-0"
        style={{ backgroundColor: color }}
      />
      {label}
      {count !== undefined && (
        <span
          className="ml-0.5 px-1 rounded-full text-white font-semibold"
          style={{ backgroundColor: color, fontSize: '10px' }}
        >
          {count}
        </span>
      )}
    </span>
  )
}
