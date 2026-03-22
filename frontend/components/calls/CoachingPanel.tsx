'use client'

import { AlertTriangle, Lightbulb } from 'lucide-react'
import { cn } from '../../lib/utils'
import { EmptyState } from '../ui/EmptyState'
import { ObjectionAlert } from '../objections/ObjectionAlert'
import { SuggestionCard } from '../suggestions/SuggestionCard'
import type { Objection, Suggestion } from '../../types'

interface CoachingPanelProps {
  objections: Objection[]
  suggestions: Suggestion[]
  onSuggestionFeedback: (id: string, accepted: boolean, rating?: number) => void
  className?: string
}

export function CoachingPanel({
  objections,
  suggestions,
  onSuggestionFeedback,
  className,
}: CoachingPanelProps) {
  const latestObjection = objections[objections.length - 1]

  return (
    <div className={cn('flex flex-col h-full overflow-y-auto', className)}>
      {/* Current Objection Alert */}
      {latestObjection && (
        <div className="p-3 border-b border-border">
          <div className="flex items-center gap-1.5 mb-2">
            <AlertTriangle size={14} className="text-error" />
            <span className="text-xs font-semibold text-error uppercase tracking-wide">
              Live Objection
            </span>
          </div>
          <ObjectionAlert objection={latestObjection} />
        </div>
      )}

      {/* Suggestions */}
      <div className="flex-1 p-3">
        <div className="flex items-center gap-1.5 mb-3">
          <Lightbulb size={14} className="text-brand" />
          <span className="text-xs font-semibold text-text-muted uppercase tracking-wide">
            AI Coaching ({suggestions.length})
          </span>
        </div>

        {suggestions.length === 0 ? (
          <EmptyState
            icon={<Lightbulb size={20} />}
            title="No suggestions yet"
            description="Coaching suggestions will appear when objections are detected"
          />
        ) : (
          <div className="space-y-3">
            {suggestions.map((s) => (
              <SuggestionCard
                key={s.id}
                suggestion={s}
                onFeedback={onSuggestionFeedback}
              />
            ))}
          </div>
        )}
      </div>

      {/* All Objections Summary */}
      {objections.length > 0 && (
        <div className="p-3 border-t border-border bg-bg/50">
          <p className="text-xs font-semibold text-text-muted mb-2 uppercase tracking-wide">
            Objections Detected ({objections.length})
          </p>
          <div className="space-y-1.5">
            {objections.map((obj) => (
              <ObjectionAlert key={obj.id} objection={obj} compact />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
