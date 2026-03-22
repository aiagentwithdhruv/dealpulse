import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, formatDistanceToNow, parseISO } from 'date-fns'
import type { DealStage, ObjectionTypeKey } from '../types'
import {
  DEAL_STAGE_LABELS,
  OBJECTION_TYPE_LABELS,
  OBJECTION_TYPE_COLORS,
  SCORE_THRESHOLDS,
} from './constants'

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

export function formatCurrency(
  value: number,
  currency = 'USD',
  notation: 'standard' | 'compact' = 'standard',
): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    notation,
    maximumFractionDigits: notation === 'compact' ? 1 : 0,
  }).format(value)
}

export function formatDate(
  dateStr: string,
  fmt = 'MMM d, yyyy',
): string {
  try {
    return format(parseISO(dateStr), fmt)
  } catch {
    return dateStr
  }
}

export function formatRelativeDate(dateStr: string): string {
  try {
    return formatDistanceToNow(parseISO(dateStr), { addSuffix: true })
  } catch {
    return dateStr
  }
}

export function formatDuration(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)}s`
  const mins = Math.floor(seconds / 60)
  const secs = Math.round(seconds % 60)
  if (mins < 60) return `${mins}m ${secs > 0 ? `${secs}s` : ''}`.trim()
  const hours = Math.floor(mins / 60)
  const remainingMins = mins % 60
  return `${hours}h ${remainingMins > 0 ? `${remainingMins}m` : ''}`.trim()
}

export function formatPercent(value: number, decimals = 0): string {
  return `${(value * 100).toFixed(decimals)}%`
}

export function getScoreColor(score: number): string {
  if (score >= SCORE_THRESHOLDS.HIGH) return '#057642'   // success
  if (score >= SCORE_THRESHOLDS.MEDIUM) return '#B45309'  // warning
  return '#B91C1C'                                         // error
}

export function getScoreLabel(score: number): string {
  if (score >= SCORE_THRESHOLDS.HIGH) return 'High'
  if (score >= SCORE_THRESHOLDS.MEDIUM) return 'Medium'
  return 'Low'
}

export function getScoreBgClass(score: number): string {
  if (score >= SCORE_THRESHOLDS.HIGH) return 'bg-success/10 text-success'
  if (score >= SCORE_THRESHOLDS.MEDIUM) return 'bg-warning/10 text-warning'
  return 'bg-error/10 text-error'
}

export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength - 3) + '...'
}

export function getDealStageLabel(stage: DealStage): string {
  return DEAL_STAGE_LABELS[stage] ?? stage
}

export function getObjectionTypeLabel(type: ObjectionTypeKey): string {
  return OBJECTION_TYPE_LABELS[type] ?? type
}

export function getObjectionTypeColor(type: ObjectionTypeKey): string {
  return OBJECTION_TYPE_COLORS[type] ?? '#6B7280'
}

export function getInitials(name: string): string {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join('')
}

export function formatNumber(n: number): string {
  return new Intl.NumberFormat('en-US').format(n)
}

export function pluralize(count: number, singular: string, plural?: string): string {
  return count === 1 ? singular : (plural ?? singular + 's')
}
