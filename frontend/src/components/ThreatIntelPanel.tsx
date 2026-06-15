import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

export function ThreatIntelPanel({ events }: Props) {
  const intel   = events.findLast(e => e.event_type === 'threat_intel')
  const verdict = events.findLast(e => e.event_type === 'skeptic_verdict')

  if (!intel) {
    return (
      <div className="panel h-full">
        <div className="panel-title">🎯 Threat Intelligence</div>
        <div className="text-gray-600 text-xs text-center mt-8">Awaiting PHANTOM...</div>
      </div>
    )
  }

  const d = intel.data as Record<string, string>
  const v = verdict?.data as Record<string, unknown> | undefined

  const displayConfidence = v?.final_confidence != null
    ? parseFloat(String(v.final_confidence))
    : d.confidence ? parseFloat(d.confidence) : null

  return (
    <div className="panel h-full overflow-y-auto">
      <div className="panel-title">🎯 Threat Intelligence</div>
      <div className="space-y-3">
        {d.matched_cve && d.matched_cve !== 'NONE' && (
          <div className="bg-red-950 border border-red-800 rounded p-2">
            <div className="text-red-400 text-xs font-bold">CVE MATCH</div>
            <div className="text-red-200 text-sm font-mono">{d.matched_cve}</div>
          </div>
        )}
        {d.matched_technique && d.matched_technique !== 'NONE' && (
          <div className="bg-orange-950 border border-orange-800 rounded p-2">
            <div className="text-orange-400 text-xs font-bold">MITRE ATT&CK</div>
            <div className="text-orange-200 text-sm font-mono">{d.matched_technique}</div>
          </div>
        )}
        {d.threat_actor && (
          <div className="bg-purple-950 border border-purple-800 rounded p-2">
            <div className="text-purple-400 text-xs font-bold">THREAT ACTOR</div>
            <div className="text-purple-200 text-sm">{d.threat_actor}</div>
          </div>
        )}

        {/* SKEPTIC verdict badge */}
        {v && (
          <div className={`rounded p-2 border ${
            v.attribution_holds
              ? 'bg-green-950 border-green-700'
              : 'bg-yellow-950 border-yellow-700'
          }`}>
            <div className={`text-xs font-bold mb-1 ${v.attribution_holds ? 'text-green-400' : 'text-yellow-400'}`}>
              🔎 SKEPTIC — {v.attribution_holds ? 'ATTRIBUTION CONFIRMED' : 'ATTRIBUTION CONTESTED'}
            </div>
            {!!v.counter_evidence && (
              <div className="text-xs text-gray-300 leading-relaxed">{String(v.counter_evidence)}</div>
            )}
          </div>
        )}

        {displayConfidence !== null && (
          <div>
            <div className="text-gray-500 text-xs mb-1">
              Confidence {v ? '(revised by SKEPTIC)' : '(PHANTOM)'}
            </div>
            <div className="w-full bg-gray-800 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${v && !v.attribution_holds ? 'bg-yellow-500' : 'bg-blue-500'}`}
                style={{ width: `${displayConfidence * 100}%` }}
              />
            </div>
            <div className="text-gray-400 text-xs mt-0.5">{(displayConfidence * 100).toFixed(0)}%</div>
          </div>
        )}
        {d.attack_description && (
          <div className="text-gray-300 text-xs leading-relaxed">{d.attack_description}</div>
        )}
      </div>
    </div>
  )
}
