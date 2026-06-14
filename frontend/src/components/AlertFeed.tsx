import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

const SEVERITY_CLASS: Record<string, string> = {
  CRITICAL: 'badge-critical',
  HIGH:     'badge-high',
  MEDIUM:   'badge-medium',
  LOW:      'badge-low',
}

export function AlertFeed({ events }: Props) {
  const alerts = events.filter(e =>
    e.event_type === 'alert_received' || e.event_type === 'triage_report'
  )

  return (
    <div className="panel h-full overflow-hidden flex flex-col">
      <div className="panel-title">🚨 Alert Feed</div>
      <div className="flex-1 overflow-y-auto space-y-2">
        {alerts.length === 0 && (
          <div className="text-gray-600 text-xs text-center mt-8">
            Waiting for alerts...
          </div>
        )}
        {alerts.map((e, i) => {
          const severity = (e.data?.severity as string) || 'UNKNOWN'
          return (
            <div key={i} className="border border-gray-700 rounded p-2 text-xs">
              <div className="flex items-center justify-between mb-1">
                <span className="font-bold text-white">{e.incident_id}</span>
                <span className={`px-2 py-0.5 rounded text-xs font-bold ${SEVERITY_CLASS[severity] || ''}`}>
                  {severity}
                </span>
              </div>
              {e.data?.reasoning && (
                <div className="text-gray-400 text-xs truncate">{e.data.reasoning as string}</div>
              )}
              <div className="text-gray-600 text-xs mt-1">
                {new Date(e.timestamp).toLocaleTimeString()}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
