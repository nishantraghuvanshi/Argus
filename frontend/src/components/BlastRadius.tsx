import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

export function BlastRadius({ events }: Props) {
  const forensics = events.findLast(e => e.event_type === 'forensic_report')

  if (!forensics) {
    return (
      <div className="panel h-full">
        <div className="panel-title">🗺️ Blast Radius</div>
        <div className="text-gray-600 text-xs text-center mt-8">Awaiting ORACLE...</div>
      </div>
    )
  }

  const d = forensics.data as Record<string, unknown>
  const customers = String(d.affected_customers || '').split(',').map(s => s.trim()).filter(Boolean)
  const nodes = String(d.affected_nodes || '').split(',').map(s => s.trim()).filter(Boolean)

  return (
    <div className="panel h-full overflow-y-auto">
      <div className="panel-title">🗺️ Blast Radius</div>
      <div className="space-y-3">
        <div>
          <div className="text-gray-500 text-xs mb-1">Affected Nodes</div>
          <div className="flex flex-wrap gap-1">
            {nodes.map((n, i) => (
              <span key={i} className="bg-red-900 text-red-300 border border-red-700 text-xs px-2 py-0.5 rounded font-mono">
                {n}
              </span>
            ))}
          </div>
        </div>
        <div>
          <div className="text-gray-500 text-xs mb-1">Affected Customers</div>
          <div className="space-y-1">
            {customers.map((c, i) => (
              <div key={i} className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
                <span className="text-xs text-gray-300">{c}</span>
              </div>
            ))}
          </div>
        </div>
        {!!d.lateral_movement_risk && (
          <div className="bg-red-950 border border-red-800 rounded p-2">
            <div className="text-red-400 text-xs font-bold">⚠️ Lateral Movement Risk: HIGH</div>
          </div>
        )}
        {!!d.blast_radius_summary && (
          <div className="text-gray-300 text-xs leading-relaxed">{String(d.blast_radius_summary)}</div>
        )}
        {!!d.attack_timeline && (
          <div>
            <div className="text-gray-500 text-xs mb-1">Timeline</div>
            <div className="text-gray-300 text-xs">{String(d.attack_timeline)}</div>
          </div>
        )}
      </div>
    </div>
  )
}
