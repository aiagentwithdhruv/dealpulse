import type { WsServerEvent } from '../types'

type MessageHandler = (event: WsServerEvent) => void
type StatusChangeHandler = (status: WsConnectionStatus) => void

export type WsConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

const MAX_RETRIES = 5
const BASE_BACKOFF_MS = 1000

export class WebSocketClient {
  private ws: WebSocket | null = null
  private url: string = ''
  private token: string = ''
  private retryCount = 0
  private retryTimeout: ReturnType<typeof setTimeout> | null = null
  private status: WsConnectionStatus = 'disconnected'
  private destroyed = false

  private messageHandlers: Map<string, MessageHandler[]> = new Map()
  private statusHandlers: StatusChangeHandler[] = []

  connect(url: string, token: string): void {
    this.url = url
    this.token = token
    this.destroyed = false
    this.retryCount = 0
    this._connect()
  }

  private _connect(): void {
    if (this.destroyed) return

    this._setStatus('connecting')

    const fullUrl = `${this.url}?token=${encodeURIComponent(this.token)}`
    this.ws = new WebSocket(fullUrl)

    this.ws.onopen = () => {
      this.retryCount = 0
      this._setStatus('connected')
    }

    this.ws.onmessage = (event: MessageEvent<string>) => {
      try {
        const parsed = JSON.parse(event.data) as WsServerEvent
        this._dispatch(parsed)
      } catch {
        // Silently ignore malformed messages
      }
    }

    this.ws.onerror = () => {
      this._setStatus('error')
    }

    this.ws.onclose = () => {
      if (this.destroyed) {
        this._setStatus('disconnected')
        return
      }
      this._scheduleReconnect()
    }
  }

  private _scheduleReconnect(): void {
    if (this.retryCount >= MAX_RETRIES) {
      this._setStatus('disconnected')
      return
    }

    const delay = BASE_BACKOFF_MS * Math.pow(2, this.retryCount)
    this.retryCount++

    this.retryTimeout = setTimeout(() => {
      if (!this.destroyed) {
        this._connect()
      }
    }, delay)
  }

  private _dispatch(event: WsServerEvent): void {
    const handlers = this.messageHandlers.get(event.type) ?? []
    const wildcardHandlers = this.messageHandlers.get('*') ?? []
    ;[...handlers, ...wildcardHandlers].forEach((h) => h(event))
  }

  private _setStatus(status: WsConnectionStatus): void {
    this.status = status
    this.statusHandlers.forEach((h) => h(status))
  }

  send(payload: Record<string, unknown>): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(payload))
    }
  }

  onMessage(eventType: string, handler: MessageHandler): () => void {
    const existing = this.messageHandlers.get(eventType) ?? []
    this.messageHandlers.set(eventType, [...existing, handler])

    return () => {
      const handlers = this.messageHandlers.get(eventType) ?? []
      this.messageHandlers.set(eventType, handlers.filter((h) => h !== handler))
    }
  }

  onStatusChange(handler: StatusChangeHandler): () => void {
    this.statusHandlers.push(handler)
    return () => {
      this.statusHandlers = this.statusHandlers.filter((h) => h !== handler)
    }
  }

  getStatus(): WsConnectionStatus {
    return this.status
  }

  disconnect(): void {
    this.destroyed = true
    if (this.retryTimeout) {
      clearTimeout(this.retryTimeout)
      this.retryTimeout = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this._setStatus('disconnected')
  }
}
