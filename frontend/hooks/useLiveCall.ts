'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import { WebSocketClient } from '../lib/ws'
import { apiClient } from '../lib/api'
import { WS_PATHS } from '../lib/constants'
import type {
  TranscriptChunk,
  Objection,
  Suggestion,
  DealScore,
  CallMetrics,
  WsServerEvent,
} from '../types'

interface UseLiveCallReturn {
  transcript: TranscriptChunk[]
  objections: Objection[]
  suggestions: Suggestion[]
  dealScore: DealScore | null
  callMetrics: CallMetrics | null
  isCallActive: boolean
  connectionStatus: string
  startCall: (callId: string) => Promise<void>
  endCall: () => void
  sendAudio: (base64Audio: string, sampleRate?: number) => void
  submitSuggestionFeedback: (suggestionId: string, accepted: boolean, rating?: number) => void
  clearState: () => void
}

export function useLiveCall(callId: string | null): UseLiveCallReturn {
  const clientRef = useRef<WebSocketClient | null>(null)
  const [transcript, setTranscript] = useState<TranscriptChunk[]>([])
  const [objections, setObjections] = useState<Objection[]>([])
  const [suggestions, setSuggestions] = useState<Suggestion[]>([])
  const [dealScore, setDealScore] = useState<DealScore | null>(null)
  const [callMetrics, setCallMetrics] = useState<CallMetrics | null>(null)
  const [isCallActive, setIsCallActive] = useState(false)
  const [connectionStatus, setConnectionStatus] = useState('disconnected')

  const clearState = useCallback(() => {
    setTranscript([])
    setObjections([])
    setSuggestions([])
    setDealScore(null)
    setCallMetrics(null)
    setIsCallActive(false)
  }, [])

  const handleWsEvent = useCallback((event: WsServerEvent) => {
    switch (event.type) {
      case 'transcript_chunk':
        setTranscript((prev) => {
          const chunk: TranscriptChunk = {
            call_id: callId ?? '',
            text: event.text,
            speaker: event.speaker,
            timestamp_start: event.timestamp_start,
            timestamp_end: event.timestamp_end,
            is_final: event.is_final,
            confidence: event.confidence,
          }
          return [...prev, chunk]
        })
        break

      case 'objection_detected':
        setObjections((prev) => {
          const objection: Objection = {
            id: event.objection_id,
            call_id: callId ?? '',
            type: event.objection_type,
            text: event.text,
            confidence: event.confidence,
            timestamp: event.timestamp,
            created_at: new Date().toISOString(),
          }
          return [...prev, objection]
        })
        break

      case 'coaching_suggestion':
        setSuggestions((prev) => {
          const suggestion: Suggestion = {
            id: event.suggestion_id,
            call_id: callId ?? '',
            objection_type: event.objection_type,
            suggested_response: event.response,
            playbook_reference: event.playbook_ref
              ? { playbook_id: event.playbook_ref.id, step_title: event.playbook_ref.step }
              : undefined,
            confidence: 0,
            model: 'gpt-4o',
            created_at: new Date().toISOString(),
          }
          return [suggestion, ...prev]
        })
        break

      case 'deal_score_update':
        setDealScore({
          deal_id: event.deal_id,
          current_score: event.score,
          previous_score: event.previous_score,
          trend: event.trend,
          factors: event.factors,
          risk_factors: [],
          model_version: 'heuristic_v1',
          last_updated_at: new Date().toISOString(),
        })
        break

      case 'call_metric':
        setCallMetrics((prev) => ({
          talk_to_listen_ratio: prev?.talk_to_listen_ratio ?? 0,
          filler_word_count: prev?.filler_word_count ?? 0,
          questions_asked_by_rep: prev?.questions_asked_by_rep ?? 0,
          questions_asked_by_prospect: prev?.questions_asked_by_prospect ?? 0,
          duration_seconds: prev?.duration_seconds ?? 0,
          [event.metric]: event.value,
        }))
        break

      case 'call_ended':
        setIsCallActive(false)
        clientRef.current?.disconnect()
        break
    }
  }, [callId])

  const startCall = useCallback(
    async (id: string) => {
      await apiClient.post(`/api/v1/calls/${id}/start`)

      const token = apiClient.getToken()
      if (!token) throw new Error('Not authenticated')

      clearState()
      setIsCallActive(true)

      const client = new WebSocketClient()
      clientRef.current = client

      client.onStatusChange(setConnectionStatus)
      client.onMessage('*', handleWsEvent)
      client.connect(WS_PATHS.LIVE_CALL(id), token)
    },
    [clearState, handleWsEvent],
  )

  const endCall = useCallback(() => {
    clientRef.current?.send({ type: 'end_call' })
    setIsCallActive(false)
  }, [])

  const sendAudio = useCallback((base64Audio: string, sampleRate = 16000) => {
    clientRef.current?.send({
      type: 'audio_chunk',
      audio: base64Audio,
      sample_rate: sampleRate,
    })
  }, [])

  const submitSuggestionFeedback = useCallback(
    (suggestionId: string, accepted: boolean, rating?: number) => {
      clientRef.current?.send({
        type: 'suggestion_feedback',
        suggestion_id: suggestionId,
        accepted,
        rating,
      })
      setSuggestions((prev) =>
        prev.map((s) =>
          s.id === suggestionId
            ? {
                ...s,
                feedback: { accepted, rating, submitted_at: new Date().toISOString() },
              }
            : s,
        ),
      )
    },
    [],
  )

  useEffect(() => {
    return () => {
      clientRef.current?.disconnect()
    }
  }, [])

  return {
    transcript,
    objections,
    suggestions,
    dealScore,
    callMetrics,
    isCallActive,
    connectionStatus,
    startCall,
    endCall,
    sendAudio,
    submitSuggestionFeedback,
    clearState,
  }
}
