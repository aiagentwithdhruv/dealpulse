'use client'

import { useState, useRef, useEffect } from 'react'
import { Search, User, Headphones } from 'lucide-react'
import { cn, formatDuration } from '../../lib/utils'
import { Input } from '../ui/Input'
import { EmptyState } from '../ui/EmptyState'
import type { TranscriptChunk } from '../../types'

interface TranscriptPanelProps {
  chunks: TranscriptChunk[]
  isLive?: boolean
  autoScroll?: boolean
  className?: string
}

export function TranscriptPanel({
  chunks,
  isLive = false,
  autoScroll = true,
  className,
}: TranscriptPanelProps) {
  const [searchQuery, setSearchQuery] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (autoScroll && isLive && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [chunks, autoScroll, isLive])

  const filteredChunks = searchQuery
    ? chunks.filter((c) =>
        c.text.toLowerCase().includes(searchQuery.toLowerCase()),
      )
    : chunks

  // Group consecutive chunks by same speaker
  const grouped: { speaker: string; chunks: TranscriptChunk[] }[] = []
  for (const chunk of filteredChunks) {
    const last = grouped[grouped.length - 1]
    if (last && last.speaker === chunk.speaker) {
      last.chunks.push(chunk)
    } else {
      grouped.push({ speaker: chunk.speaker, chunks: [chunk] })
    }
  }

  return (
    <div className={cn('flex flex-col h-full', className)}>
      <div className="p-3 border-b border-border">
        <Input
          placeholder="Search transcript..."
          leftIcon={<Search size={14} />}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="h-8 text-xs"
        />
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {chunks.length === 0 ? (
          <EmptyState
            icon={<Headphones size={22} />}
            title={isLive ? 'Waiting for transcript...' : 'No transcript available'}
            description={
              isLive
                ? 'Transcript will appear here as the call progresses'
                : 'This call has no transcript data'
            }
          />
        ) : filteredChunks.length === 0 ? (
          <EmptyState
            icon={<Search size={22} />}
            title="No matches"
            description={`No transcript segments match "${searchQuery}"`}
          />
        ) : (
          grouped.map((group, idx) => (
            <div key={idx} className="flex gap-2.5">
              <div className="shrink-0 mt-0.5">
                <div
                  className={cn(
                    'w-7 h-7 rounded-full flex items-center justify-center',
                    group.speaker === 'rep'
                      ? 'bg-brand/10 text-brand'
                      : 'bg-gray-100 text-text-muted',
                  )}
                >
                  {group.speaker === 'rep' ? (
                    <User size={13} />
                  ) : (
                    <Headphones size={13} />
                  )}
                </div>
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-semibold text-text-primary capitalize">
                    {group.speaker === 'rep' ? 'You' : 'Prospect'}
                  </span>
                  <span className="text-xs text-text-muted">
                    {formatDuration(group.chunks[0].timestamp_start)}
                  </span>
                </div>
                <p className="text-sm text-text-primary leading-relaxed">
                  {group.chunks.map((c, i) => (
                    <span
                      key={i}
                      className={cn(
                        'transition-opacity',
                        !c.is_final && 'opacity-60',
                        searchQuery &&
                          c.text.toLowerCase().includes(searchQuery.toLowerCase()) &&
                          'bg-yellow-100 rounded',
                      )}
                    >
                      {i > 0 ? ' ' : ''}
                      {c.text}
                    </span>
                  ))}
                </p>
              </div>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
