import { useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import { useSSE } from './hooks/useSSE'
import { AlertTrigger } from './components/AlertTrigger'
import { AlertFeed } from './components/AlertFeed'
import { AgentGraph } from './components/AgentGraph'
import { BandThread } from './components/BandThread'
import { ThreatIntelPanel } from './components/ThreatIntelPanel'
import { BlastRadius } from './components/BlastRadius'
import { ApprovalPanel } from './components/ApprovalPanel'

export default function App() {
  const { events, connected, removeIncident } = useSSE()
  const [activeIncidentId, setActiveIncidentId] = useState<string | null>(null)

  const API_BASE: string = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

  const handleDeleteIncident = async (incidentId: string) => {
    try {
      await axios.delete(`${API_BASE}/incidents/${incidentId}`)
      removeIncident(incidentId)
      if (activeIncidentId === incidentId) {
        const remaining = incidents.filter(id => id !== incidentId)
        setActiveIncidentId(remaining.length > 0 ? remaining[remaining.length - 1] : null)
      }
    } catch (err) {
      console.error('Delete incident failed', err)
    }
  }

  // Unique incident IDs in arrival order (only from alert_received events)
  const incidents = useMemo(() => {
    const seen = new Set<string>()
    const ids: string[] = []
    events
      .filter(e => e.event_type === 'alert_received')
      .forEach(e => {
        if (!seen.has(e.incident_id)) {
          seen.add(e.incident_id)
          ids.push(e.incident_id)
        }
      })
    return ids
  }, [events])

  // Auto-advance to the newest incident whenever a new one is added.
  // Respects manual selection: only fires when incidents.length changes,
  // not on every new event for an existing incident.
  useEffect(() => {
    if (incidents.length > 0) {
      setActiveIncidentId(incidents[incidents.length - 1])
    }
  }, [incidents.length]) // eslint-disable-line react-hooks/exhaustive-deps

  // All panels receive only events for the active incident
  const activeEvents = useMemo(
    () => activeIncidentId
      ? events.filter(e => e.incident_id === activeIncidentId)
      : [],
    [events, activeIncidentId]
  )

  // Per-incident resolved state for tab badge
  const resolvedIncidents = useMemo(() => {
    const resolved = new Set<string>()
    events
      .filter(e => e.event_type === 'execution_report' || e.event_type === 'rejected')
      .forEach(e => resolved.add(e.incident_id))
    return resolved
  }, [events])

  return (
    <div className="min-h-screen p-4" style={{ background: '#0a0a0f' }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-wider">◈ ARGUS</h1>
          <p className="text-xs text-gray-500">AI Infrastructure Security Operations Center</p>
        </div>

        <div className="flex items-center gap-3">
          <AlertTrigger />

          {/* Incident tabs — each has an × to remove that incident */}
          {incidents.length > 0 && (
            <div className="flex items-center gap-1">
              <span className="text-xs text-gray-600 mr-1">INCIDENT</span>
              {incidents.map(id => {
                const isActive   = activeIncidentId === id
                const isResolved = resolvedIncidents.has(id)
                return (
                  <div key={id} className="flex items-center">
                    <button
                      onClick={() => setActiveIncidentId(id)}
                      className={`text-xs font-mono pl-2.5 pr-1 py-1 rounded-l border-y border-l transition-colors ${
                        isActive
                          ? 'bg-yellow-950 border-yellow-600 text-yellow-300'
                          : 'bg-gray-800 border-gray-600 text-gray-400 hover:bg-gray-700 hover:text-gray-300'
                      }`}
                    >
                      {id}
                      {isResolved && <span className="ml-1 text-green-500">✓</span>}
                    </button>
                    <button
                      onClick={() => handleDeleteIncident(id)}
                      title={`Remove ${id}`}
                      className={`text-xs px-1.5 py-1 rounded-r border-y border-r transition-colors ${
                        isActive
                          ? 'bg-yellow-950 border-yellow-600 text-yellow-600 hover:text-red-400'
                          : 'bg-gray-800 border-gray-600 text-gray-600 hover:text-red-400 hover:bg-gray-700'
                      }`}
                    >
                      ×
                    </button>
                  </div>
                )
              })}
            </div>
          )}

          {/* Connection indicator */}
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${connected ? 'bg-green-400 animate-pulse' : 'bg-red-500'}`} />
            <span className="text-xs text-gray-400">{connected ? 'LIVE' : 'DISCONNECTED'}</span>
          </div>
        </div>
      </div>

      {/* 6-panel grid */}
      <div className="grid grid-cols-3 grid-rows-2 gap-3" style={{ height: 'calc(100vh - 100px)' }}>
        <AlertFeed events={activeEvents} />
        <AgentGraph events={activeEvents} />
        <BandThread events={activeEvents} />
        <ThreatIntelPanel events={activeEvents} />
        <BlastRadius events={activeEvents} />
        <ApprovalPanel events={activeEvents} />
      </div>
    </div>
  )
}
