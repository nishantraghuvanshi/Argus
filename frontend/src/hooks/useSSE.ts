import { useEffect, useRef, useState } from 'react'

export interface DashboardEvent {
  event_type: string
  agent: string
  incident_id: string
  timestamp: string
  data: Record<string, unknown>
  message: string
}

// VITE_API_BASE is set at build time for production deployments.
// Falls back to localhost for local dev.
const API_BASE: string = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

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

  const removeIncident = (incidentId: string) => {
    setEvents(prev => prev.filter(e => e.incident_id !== incidentId))
  }

  return { events, connected, apiBase: API_BASE, removeIncident }
}
