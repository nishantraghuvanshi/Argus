import { useEffect, useRef } from 'react'
import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

const AGENT_COLORS: Record<string, string> = {
  SENTINEL: 'text-blue-400',
  IRIS:     'text-green-400',
  PHANTOM:  'text-purple-400',
  ORACLE:   'text-yellow-400',
  GUARDIAN: 'text-orange-400',
  HUMAN:    'text-red-400',
  SKEPTIC:  'text-pink-400',
  SIEM:     'text-gray-400',
}

const AGENT_BORDERS: Record<string, string> = {
  SENTINEL: 'border-blue-700',
  IRIS:     'border-green-700',
  PHANTOM:  'border-purple-700',
  ORACLE:   'border-yellow-700',
  GUARDIAN: 'border-orange-700',
  HUMAN:    'border-red-600',
  SKEPTIC:  'border-pink-700',
  SIEM:     'border-gray-600',
}

const TYPE_LABELS: Record<string, string> = {
  triage_report:           '🔍 TRIAGE_REPORT',
  threat_intel:            '🎯 THREAT_INTEL',
  skeptic_verdict:         '🔎 SKEPTIC_VERDICT',
  forensic_report:         '🔬 FORENSIC_REPORT',
  containment_plan:        '🛡️ CONTAINMENT_PLAN',
  human_approval_required: '🔴 HUMAN APPROVAL REQUIRED',
  approved:                '✅ HUMAN APPROVED',
  rejected:                '❌ HUMAN REJECTED',
  execution_report:        '⚡ EXECUTION_REPORT',
  incident_closed:         '🔒 INCIDENT CLOSED',
  alert_received:          '🚨 ALERT RECEIVED',
  agent_message:           '💬 MESSAGE',
}

function s(v: unknown): string { return String(v ?? '').trim() }

function EventDetail({ event }: { event: DashboardEvent }) {
  const d = event.data as Record<string, unknown>

  switch (event.event_type) {

    case 'alert_received': {
      const scenario = s(d.scenario).replace(/_/g, ' ').toUpperCase()
      return scenario ? (
        <div className="mt-1">
          <span className="text-xs bg-gray-700 text-gray-300 px-1.5 py-0.5 rounded font-mono">
            {scenario}
          </span>
        </div>
      ) : null
    }

    case 'triage_report': {
      const sev = s(d.severity)
      const conf = d.confidence ? (parseFloat(s(d.confidence)) * 100).toFixed(0) : null
      const fp   = Boolean(d.false_positive)
      const sevBg = sev === 'CRITICAL' ? 'bg-red-900 text-red-300' :
                    sev === 'HIGH'     ? 'bg-orange-900 text-orange-300' :
                    sev === 'MEDIUM'   ? 'bg-yellow-900 text-yellow-300' :
                                         'bg-gray-700 text-gray-300'
      return (
        <div className="mt-1 flex flex-wrap gap-1 items-center">
          {sev && <span className={`text-xs px-1.5 py-0.5 rounded font-bold ${sevBg}`}>{sev}</span>}
          {fp  && <span className="text-xs bg-green-900 text-green-300 px-1.5 py-0.5 rounded font-bold">FALSE POSITIVE</span>}
          {conf && <span className="text-xs text-gray-500">{conf}% confidence</span>}
        </div>
      )
    }

    case 'threat_intel': {
      const cve   = s(d.matched_cve)
      const actor = s(d.threat_actor)
      const tech  = s(d.matched_technique)
      const conf  = d.confidence ? (parseFloat(s(d.confidence)) * 100).toFixed(0) : null
      return (
        <div className="mt-1 space-y-1">
          {cve && cve !== 'NONE' && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs bg-red-900 text-red-300 px-1.5 py-0.5 rounded font-mono font-bold">{cve}</span>
            </div>
          )}
          <div className="flex flex-wrap gap-1.5 items-center">
            {actor && <span className="text-xs text-purple-300">{actor}</span>}
            {tech && tech !== 'NONE' && (
              <span className="text-xs text-orange-300 font-mono bg-orange-950 px-1 py-0.5 rounded">{tech}</span>
            )}
            {conf && <span className="text-xs text-gray-500">{conf}% conf</span>}
          </div>
        </div>
      )
    }

    case 'skeptic_verdict': {
      const holds = Boolean(d.attribution_holds)
      const conf  = d.final_confidence ? (parseFloat(s(d.final_confidence)) * 100).toFixed(0) : null
      const evidence = s(d.counter_evidence)
      return (
        <div className="mt-1 space-y-1">
          <div className="flex items-center gap-1.5">
            <span className={`text-xs px-1.5 py-0.5 rounded font-bold ${
              holds ? 'bg-green-900 text-green-300' : 'bg-yellow-900 text-yellow-300'
            }`}>
              {holds ? 'CONFIRMED' : 'CONTESTED'}
            </span>
            {conf && (
              <span className="text-xs text-gray-500">revised to {conf}%</span>
            )}
          </div>
          {!holds && evidence && evidence !== 'No credible alternative found' && (
            <div className="text-xs text-gray-400 line-clamp-2 leading-relaxed">{evidence}</div>
          )}
        </div>
      )
    }

    case 'forensic_report': {
      const nodes = s(d.affected_nodes).split(',').map(n => n.trim()).filter(Boolean)
      const lateral = Boolean(d.lateral_movement_risk)
      const customers = s(d.affected_customers).split(',').map(c => c.trim()).filter(Boolean)
      return (
        <div className="mt-1 space-y-1">
          {nodes.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {nodes.slice(0, 3).map((n, i) => (
                <span key={i} className="text-xs bg-red-950 text-red-300 border border-red-800 px-1.5 py-0.5 rounded font-mono">
                  {n}
                </span>
              ))}
              {nodes.length > 3 && (
                <span className="text-xs text-gray-500">+{nodes.length - 3} more</span>
              )}
            </div>
          )}
          <div className="flex flex-wrap gap-1.5 items-center">
            {customers.length > 0 && (
              <span className="text-xs text-gray-400">{customers.length} customer{customers.length !== 1 ? 's' : ''} affected</span>
            )}
            {lateral && (
              <span className="text-xs text-red-400 font-bold">⚠ Lateral movement</span>
            )}
          </div>
        </div>
      )
    }

    case 'containment_plan': {
      const risk    = s(d.overall_risk)
      const actions = (d.actions as Array<unknown>) || []
      const regs    = s(d.regulatory_notifications)
      const riskBg  = risk === 'HIGH'   ? 'bg-red-900 text-red-300' :
                      risk === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300' :
                                          'bg-green-900 text-green-300'
      return (
        <div className="mt-1 space-y-1">
          <div className="flex flex-wrap gap-1.5 items-center">
            {risk && (
              <span className={`text-xs px-1.5 py-0.5 rounded font-bold ${riskBg}`}>Risk: {risk}</span>
            )}
            {actions.length > 0 && (
              <span className="text-xs text-gray-400">{actions.length} action{actions.length !== 1 ? 's' : ''}</span>
            )}
          </div>
          {regs && (
            <div className="flex items-center gap-1">
              <span className="text-xs text-yellow-400">⚖</span>
              <span className="text-xs text-yellow-300 line-clamp-1">{regs}</span>
            </div>
          )}
        </div>
      )
    }

    case 'execution_report': {
      const executed = (d.actions_executed as string[]) || []
      const nodes    = s(d.nodes_isolated)
      return (
        <div className="mt-1 space-y-1">
          <div className="flex flex-wrap gap-1.5 items-center">
            <span className="text-xs bg-green-900 text-green-300 px-1.5 py-0.5 rounded font-bold">CONTAINED</span>
            {executed.length > 0 && (
              <span className="text-xs text-gray-400">{executed.length} action{executed.length !== 1 ? 's' : ''} executed</span>
            )}
          </div>
          {nodes && (
            <div className="text-xs text-gray-400">
              Isolated: <span className="font-mono text-red-300">{nodes}</span>
            </div>
          )}
        </div>
      )
    }

    case 'approved': return (
      <div className="mt-1">
        <span className="text-xs bg-green-900 text-green-300 border border-green-700 px-2 py-0.5 rounded font-bold">
          CONTAINMENT AUTHORISED
        </span>
      </div>
    )

    case 'rejected': return (
      <div className="mt-1">
        <span className="text-xs bg-red-900 text-red-300 border border-red-700 px-2 py-0.5 rounded font-bold">
          PLAN REJECTED — STAND DOWN
        </span>
      </div>
    )

    default: return null
  }
}

export function BandThread({ events }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [events])

  const relevant = events.filter(e => e.event_type !== 'agent_thinking')

  return (
    <div className="panel h-full overflow-hidden flex flex-col">
      <div className="panel-title">💬 Incident Room</div>
      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        {relevant.length === 0 && (
          <div className="text-gray-600 text-xs text-center mt-8">
            No incident active
          </div>
        )}
        {relevant.map((e, i) => (
          <div
            key={i}
            className={`border-l-2 pl-3 py-0.5 ${AGENT_BORDERS[e.agent] || 'border-gray-700'}`}
          >
            <div className="flex items-center gap-2 mb-0.5">
              <span className={`text-xs font-bold ${AGENT_COLORS[e.agent] || 'text-gray-300'}`}>
                {e.agent}
              </span>
              <span className="text-gray-600 text-xs">
                {new Date(e.timestamp).toLocaleTimeString()}
              </span>
              <span className="text-gray-600 text-xs font-mono ml-auto">
                {TYPE_LABELS[e.event_type] ? TYPE_LABELS[e.event_type].split(' ').slice(1).join(' ') : e.event_type}
              </span>
            </div>
            <EventDetail event={e} />
            {e.message && (
              <div className="text-xs text-gray-400 mt-1 line-clamp-2 leading-relaxed">
                {e.message}
              </div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
