'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import { WebSocketClient } from '../lib/ws'
import type { WsConnectionStatus, WsServerEvent } from '../lib/ws'

export type { WsConnectionStatus }

interface UseWebSocketOptions {
  url: string
  token: string
  enabled?: boolean
}

interface UseWebSocketReturn {
  connectionStatus: WsConnectionStatus
  lastMessage: WsServerEvent | null
  sendMessage: (payload: Record<string, unknown>) => void
  connect: () => void
  disconnect: () => void
}

export function useWebSocket({
  url,
  token,
  enabled = true,
}: UseWebSocketOptions): UseWebSocketReturn {
  const clientRef = useRef<WebSocketClient | null>(null)
  const [connectionStatus, setConnectionStatus] = useState<WsConnectionStatus>('disconnected')
  const [lastMessage, setLastMessage] = useState<WsServerEvent | null>(null)

  const connect = useCallback(() => {
    if (!url || !token) return
    if (!clientRef.current) {
      clientRef.current = new WebSocketClient()
    }
    const client = clientRef.current

    client.onStatusChange(setConnectionStatus)
    client.onMessage('*', (event) => setLastMessage(event))
    client.connect(url, token)
  }, [url, token])

  const disconnect = useCallback(() => {
    clientRef.current?.disconnect()
  }, [])

  const sendMessage = useCallback((payload: Record<string, unknown>) => {
    clientRef.current?.send(payload)
  }, [])

  useEffect(() => {
    if (!enabled || !url || !token) return

    connect()

    return () => {
      clientRef.current?.disconnect()
      clientRef.current = null
    }
  }, [enabled, url, token, connect])

  return { connectionStatus, lastMessage, sendMessage, connect, disconnect }
}
