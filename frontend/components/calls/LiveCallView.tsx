'use client'

import { useState } from 'react'
import { PhoneOff, Wifi, WifiOff, Clock } from 'lucide-react'
import { cn, formatDuration } from '../../lib/utils'
import { Button } from '../ui/Button'
import { ScoreGauge } from '../ui/ScoreGauge'
import { TranscriptPanel } from './TranscriptPanel'
import { CoachingPanel } from './CoachingPanel'
import type { TranscriptChunk, Objection, Suggestion, DealScore, CallMetrics } from '../../types'

interface LiveCallViewProps {
  callId: string
  transcript: TranscriptChunk[]
  objections: Objection[]
  suggestions: Suggestion[]
  dealScore: DealScore | null
  callMetrics: CallMetrics | null
  connectionStatus: string
  isCallActive: boolean
  onEndCall: () => void
  onSuggestionFeedback: (id: string, accepted: boolean, rating?: number) => void
}

export function LiveCallView({
  callId,
  transcript,
  objections,
  suggestions,
  dealScore,
  callMetrics,
  connectionStatus,
  isCallActive,
  onEndCall,
  onSuggestionFeedback,
}: LiveCallViewProps) {
  const [activeTab, setActiveTab] = useState<'transcript' | 'coaching'>('transcript')
  const isConnected = connectionStatus === 'connected'

  return (
    <div className="flex flex-col h-full">
      {/* Live Call Header */}
      <div className="flex items-center gap-3 px-4 py-3 bg-surface border-b border-border">
        <div className="flex items-center gap-2">
          {isConnected ? (
            <>
              <span className="w-2 h-2 rounded-full bg-success animate-pulse" />
              <span className="text-sm font-semibold text-success">Live</span>
            </>
          ) : (
            <>
              <span className="w-2 h-2 rounded-full bg-error" />
              <span className="text-sm font-semibold text-error capitalize">
                {connectionStatus}
              </span>
            </>
          )}
        </div>

        <div className="flex items-center gap-1 text-xs text-text-muted">
          {isConnected ? <Wifi size={12} /> : <WifiOff size={12} />}
          <span className="font-mono">{callId.slice(0, 8)}</span>
        </div>

        {callMetrics?.duration_seconds && (
          <div className="flex items-center gap-1 text-xs text-text-muted">
            <Clock size={12} />
            <span className="font-mono tabular-nums">
              {formatDuration(callMetrics.duration_seconds)}
            </span>
          </div>
        )}

        <div className="ml-auto flex items-center gap-3">
          {dealScore && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-text-muted">Deal Score</span>
              <ScoreGauge score={dealScore.current_score} size="sm" />
            </div>
          )}
          <Button
            variant="danger"
            size="sm"
            icon={<PhoneOff size={14} />}
            onClick={onEndCall}
            disabled={!isCallActive}
          >
            End Call
          </Button>
        </div>
      </div>

      {/* Metrics Row */}
      {callMetrics && (
        <div className="flex gap-4 px-4 py-2 bg-bg border-b border-border text-xs">
          <div className="flex items-center gap-1">
            <span className="text-text-muted">Talk ratio:</span>
            <span className="font-semibold text-text-primary">
              {Math.round(callMetrics.talk_to_listen_ratio * 100)}%
            </span>
          </div>
          <div className="flex items-center gap-1">
            <span className="text-text-muted">Questions:</span>
            <span className="font-semibold text-text-primary">
              {callMetrics.questions_asked_by_rep} asked
            </span>
          </div>
          <div className="flex items-center gap-1">
            <span className="text-text-muted">Objections:</span>
            <span
              className={cn(
                'font-semibold',
                objections.length > 0 ? 'text-error' : 'text-success',
              )}
            >
              {objections.length}
            </span>
          </div>
        </div>
      )}

      {/* Mobile Tabs */}
      <div className="flex border-b border-border lg:hidden">
        <button
          className={cn(
            'flex-1 py-2 text-sm font-medium transition-colors',
            activeTab === 'transcript'
              ? 'text-brand border-b-2 border-brand'
              : 'text-text-muted',
          )}
          onClick={() => setActiveTab('transcript')}
        >
          Transcript
          <span className="ml-1.5 text-xs bg-gray-100 rounded-full px-1.5 py-0.5">
            {transcript.length}
          </span>
        </button>
        <button
          className={cn(
            'flex-1 py-2 text-sm font-medium transition-colors',
            activeTab === 'coaching'
              ? 'text-brand border-b-2 border-brand'
              : 'text-text-muted',
          )}
          onClick={() => setActiveTab('coaching')}
        >
          Coaching
          {suggestions.length > 0 && (
            <span className="ml-1.5 text-xs bg-brand text-white rounded-full px-1.5 py-0.5">
              {suggestions.length}
            </span>
          )}
        </button>
      </div>

      {/* Content: Two-panel on desktop, tabbed on mobile */}
      <div className="flex flex-1 min-h-0">
        <div
          className={cn(
            'flex-1 border-r border-border',
            activeTab === 'coaching' ? 'hidden lg:flex' : 'flex',
            'flex-col',
          )}
        >
          <TranscriptPanel chunks={transcript} isLive autoScroll />
        </div>
        <div
          className={cn(
            'w-80 xl:w-96',
            activeTab === 'transcript' ? 'hidden lg:flex' : 'flex flex-1 lg:flex-none',
            'flex-col',
          )}
        >
          <CoachingPanel
            objections={objections}
            suggestions={suggestions}
            onSuggestionFeedback={onSuggestionFeedback}
          />
        </div>
      </div>
    </div>
  )
}
