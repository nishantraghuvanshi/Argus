import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

export function AlertFeed({ events }: Props) {
  // One card per incident — enriches as triage arrives
  type IncidentEntry = { received: DashboardEvent | null; triage: DashboardEvent | null }
  const incidentMap = new Map<string, IncidentEntry>()

  events
    .filter(e => e.event_type === 'alert_received' || e.event_type === 'triage_report')
    .forEach(e => {
      if (!incidentMap.has(e.incident_id)) {
        incidentMap.set(e.incident_id, { received: null, triage: null })
      }
      const entry = incidentMap.get(e.incident_id)!
      if (e.event_type === 'alert_received') entry.received = e
      if (e.event_type === 'triage_report')  entry.triage   = e
    })

  const incidents = Array.from(incidentMap.entries())

  return (
    <div className="panel h-full overflow-hidden flex flex-col">
      <div className="panel-title">🚨 Alert Feed</div>
      <div className="flex-1 overflow-y-auto space-y-2">
        {incidents.length === 0 && (
          <div className="text-gray-600 text-xs text-center mt-8">
            Waiting for alerts…
          </div>
        )}
        {incidents.map(([incidentId, { received, triage }]) => {
          const severity   = (triage?.data?.severity as string) || null
          const fp         = Boolean(triage?.data?.false_positive)
          const detail     = (received?.data?.detail as string) || ''
          const node       = (received?.data?.node as string) || ''
          const reasoning  = (triage?.data?.reasoning as string) || ''
          const confidence = triage?.data?.confidence
            ? (parseFloat(String(triage.data.confidence)) * 100).toFixed(0)
            : null
          const timestamp  = triage?.timestamp || received?.timestamp || ''

          const borderBg =
            fp                       ? 'border-green-800 bg-green-950/20' :
            severity === 'CRITICAL'  ? 'border-red-800 bg-red-950/20' :
            severity === 'HIGH'      ? 'border-orange-800 bg-orange-950/20' :
            severity === 'MEDIUM'    ? 'border-yellow-800 bg-yellow-950/20' :
            severity === 'LOW'       ? 'border-gray-700 bg-gray-800/20' :
                                       'border-gray-700 bg-gray-900/10'

          const sevBadge =
            fp                       ? 'bg-green-900 text-green-300' :
            severity === 'CRITICAL'  ? 'bg-red-900 text-red-300' :
            severity === 'HIGH'      ? 'bg-orange-900 text-orange-300' :
            severity === 'MEDIUM'    ? 'bg-yellow-900 text-yellow-300' :
            severity === 'LOW'       ? 'bg-gray-700 text-gray-300' : ''

          return (
            <div key={incidentId} className={`border rounded-lg p-2.5 text-xs ${borderBg}`}>
              {/* Header row */}
              <div className="flex items-start justify-between gap-2 mb-1.5">
                <span className="font-bold text-white font-mono">{incidentId}</span>
                <div className="flex items-center gap-1 flex-shrink-0">
                  {fp && (
                    <span className="text-xs bg-green-900 text-green-300 px-1.5 py-0.5 rounded font-bold">FALSE POS</span>
                  )}
                  {severity && !fp && (
                    <span className={`text-xs px-1.5 py-0.5 rounded font-bold ${sevBadge}`}>{severity}</span>
                  )}
                  {!triage && (
                    <span className="text-xs text-gray-500 animate-pulse">triaging…</span>
                  )}
                </div>
              </div>

              {/* Node */}
              {node && (
                <div className="text-gray-500 font-mono mb-1">{node}</div>
              )}

              {/* Raw anomaly detail */}
              {detail && (
                <div className="text-gray-300 line-clamp-3 leading-relaxed mb-1">{detail}</div>
              )}

              {/* IRIS reasoning (once triage arrives) */}
              {reasoning && (
                <div className="text-gray-400 line-clamp-2 leading-relaxed border-t border-gray-700/50 pt-1">
                  {reasoning}
                </div>
              )}

              {/* Footer */}
              <div className="flex items-center justify-between mt-1.5 pt-1 border-t border-gray-700/30">
                {confidence && (
                  <span className="text-gray-500">{confidence}% confidence</span>
                )}
                {timestamp && (
                  <span className="text-gray-600 ml-auto">
                    {new Date(timestamp).toLocaleTimeString()}
                  </span>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
