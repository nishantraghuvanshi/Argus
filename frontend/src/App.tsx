import { useSSE } from './hooks/useSSE'
import { AlertTrigger } from './components/AlertTrigger'
import { AlertFeed } from './components/AlertFeed'
import { AgentGraph } from './components/AgentGraph'
import { BandThread } from './components/BandThread'
import { ThreatIntelPanel } from './components/ThreatIntelPanel'
import { BlastRadius } from './components/BlastRadius'
import { ApprovalPanel } from './components/ApprovalPanel'

export default function App() {
  const { events, connected } = useSSE()

  const latestIncident = events.length > 0
    ? events[events.length - 1].incident_id
    : null

  return (
    <div className="min-h-screen p-4" style={{ background: '#0a0a0f' }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-wider">
            ◈ ARGUS
          </h1>
          <p className="text-xs text-gray-500">AI Infrastructure Security Operations Center</p>
        </div>
        <div className="flex items-center gap-4">
          <AlertTrigger />
          {latestIncident && (
            <div className="text-xs font-mono text-yellow-400 bg-yellow-950 border border-yellow-800 px-3 py-1 rounded">
              ACTIVE: {latestIncident}
            </div>
          )}
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${connected ? 'bg-green-400 animate-pulse' : 'bg-red-500'}`} />
            <span className="text-xs text-gray-400">{connected ? 'LIVE' : 'DISCONNECTED'}</span>
          </div>
        </div>
      </div>

      {/* 6-panel grid: 3 top, 3 bottom */}
      <div className="grid grid-cols-3 grid-rows-2 gap-3" style={{ height: 'calc(100vh - 100px)' }}>
        {/* Row 1 */}
        <AlertFeed events={events} />
        <AgentGraph events={events} />
        <BandThread events={events} />

        {/* Row 2 */}
        <ThreatIntelPanel events={events} />
        <BlastRadius events={events} />
        <ApprovalPanel events={events} />
      </div>
    </div>
  )
}
