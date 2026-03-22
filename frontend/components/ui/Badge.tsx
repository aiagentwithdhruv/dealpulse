import { type HTMLAttributes } from 'react'
import { cn } from '../../lib/utils'
import type { DealStage, ObjectionTypeKey, CallStatus, LeadStatus } from '../../types'
import { DEAL_STAGE_LABELS, OBJECTION_TYPE_COLORS } from '../../lib/constants'

type BadgeVariant = 'default' | 'success' | 'warning' | 'error' | 'info' | 'muted'

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant
}

const variantStyles: Record<BadgeVariant, string> = {
  default: 'bg-brand/10 text-brand',
  success: 'bg-success/10 text-success',
  warning: 'bg-warning/10 text-warning',
  error: 'bg-error/10 text-error',
  info: 'bg-blue-50 text-blue-700',
  muted: 'bg-gray-100 text-text-muted',
}

export function Badge({
  variant = 'default',
  className,
  children,
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium',
        variantStyles[variant],
        className,
      )}
      {...props}
    >
      {children}
    </span>
  )
}

const dealStageVariants: Record<DealStage, BadgeVariant> = {
  prospecting: 'muted',
  qualification: 'info',
  discovery: 'info',
  demo: 'default',
  proposal: 'warning',
  negotiation: 'warning',
  closed_won: 'success',
  closed_lost: 'error',
}

export function DealStageBadge({ stage }: { stage: DealStage }) {
  return (
    <Badge variant={dealStageVariants[stage]}>
      {DEAL_STAGE_LABELS[stage]}
    </Badge>
  )
}

const callStatusVariants: Record<CallStatus, BadgeVariant> = {
  created: 'muted',
  active: 'success',
  ended: 'default',
  failed: 'error',
  processing: 'warning',
}

const callStatusLabels: Record<CallStatus, string> = {
  created: 'Scheduled',
  active: 'Live',
  ended: 'Completed',
  failed: 'Failed',
  processing: 'Processing',
}

export function CallStatusBadge({ status }: { status: CallStatus }) {
  return (
    <Badge variant={callStatusVariants[status]}>
      {status === 'active' && (
        <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
      )}
      {callStatusLabels[status]}
    </Badge>
  )
}

export function ObjectionTypeBadge({ type }: { type: ObjectionTypeKey }) {
  const color = OBJECTION_TYPE_COLORS[type]
  return (
    <span
      className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium"
      style={{ backgroundColor: color + '18', color }}
    >
      {type.charAt(0).toUpperCase() + type.slice(1)}
    </span>
  )
}

const leadStatusVariants: Record<LeadStatus, BadgeVariant> = {
  new: 'info',
  contacted: 'default',
  qualified: 'success',
  unqualified: 'muted',
  converted: 'success',
  nurturing: 'warning',
  lost: 'error',
}

export function LeadStatusBadge({ status }: { status: LeadStatus }) {
  return (
    <Badge variant={leadStatusVariants[status]}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </Badge>
  )
}
