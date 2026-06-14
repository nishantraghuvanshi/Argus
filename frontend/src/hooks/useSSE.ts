import { useEffect, useRef, useState } from 'react'

export interface DashboardEvent {
  event_type: string
  agent: string
  incident_id: string
  timestamp: string
  data: Record<string, unknown>
  message: string
}

// Direct FastAPI URL — bypass Vite proxy for SSE (long-lived connections
// don't work reliably through Vite's proxy without extra config).
const API_BASE = 'http://localhost:8000'

export function useSSE() {
  const [events, setEvents] = useState<DashboardEvent[]>([])
  const [connected, setConnected] = useState(false)
  const esRef = useRef<EventSource | null>(null)

  useEffect(() => {
    const es = new EventSource(`${API_BASE}/stream`)
    esRef.current = es

    es.onopen = () => setConnected(true)
    es.onerror = () => setConnected(false)

    es.onmessage = (e) => {
      try {
        const event: DashboardEvent = JSON.parse(e.data)
        setEvents(prev => [...prev, event])
      } catch {}
    }

    return () => {
      es.close()
      setConnected(false)
    }
  }, [])

  return { events, connected, apiBase: API_BASE }
}
