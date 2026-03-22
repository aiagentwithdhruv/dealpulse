'use client'

import { useState } from 'react'
import { ThumbsUp, ThumbsDown, BookOpen, Sparkles } from 'lucide-react'
import { cn, getObjectionTypeLabel } from '../../lib/utils'
import { Card } from '../ui/Card'
import { ObjectionTypeBadge } from '../ui/Badge'
import { Button } from '../ui/Button'
import type { Suggestion } from '../../types'

interface SuggestionCardProps {
  suggestion: Suggestion
  onFeedback: (id: string, accepted: boolean, rating?: number) => void
  className?: string
}

export function SuggestionCard({ suggestion, onFeedback, className }: SuggestionCardProps) {
  const [copied, setCopied] = useState(false)
  const hasFeedback = suggestion.feedback !== undefined

  const handleCopy = async () => {
    await navigator.clipboard.writeText(suggestion.suggested_response)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <Card
      className={cn(
        'border-l-4',
        hasFeedback && suggestion.feedback?.accepted && 'border-l-success',
        hasFeedback && !suggestion.feedback?.accepted && 'border-l-error',
        !hasFeedback && 'border-l-brand',
        className,
      )}
      padding="none"
    >
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <Sparkles size={13} className="text-brand shrink-0" />
          <ObjectionTypeBadge type={suggestion.objection_type} />
          {suggestion.playbook_reference && (
            <span className="flex items-center gap-1 text-xs text-text-muted ml-auto">
              <BookOpen size={11} />
              {suggestion.playbook_reference.step_title}
            </span>
          )}
        </div>

        <p className="text-sm text-text-primary leading-relaxed">
          {suggestion.suggested_response}
        </p>

        <div className="flex items-center gap-2 mt-3">
          {!hasFeedback ? (
            <>
              <Button
                variant="secondary"
                size="sm"
                icon={<ThumbsUp size={12} />}
                onClick={() => onFeedback(suggestion.id, true)}
                className="flex-1 text-success border-success/30 hover:bg-success/5"
              >
                Use This
              </Button>
              <Button
                variant="secondary"
                size="sm"
                icon={<ThumbsDown size={12} />}
                onClick={() => onFeedback(suggestion.id, false)}
                className="flex-1 text-error border-error/30 hover:bg-error/5"
              >
                Dismiss
              </Button>
              <Button
                variant="tertiary"
                size="sm"
                onClick={handleCopy}
              >
                {copied ? 'Copied!' : 'Copy'}
              </Button>
            </>
          ) : (
            <span className="text-xs text-text-muted">
              {suggestion.feedback?.accepted ? '✓ Used this response' : '✗ Dismissed'}
            </span>
          )}
        </div>
      </div>
    </Card>
  )
}
