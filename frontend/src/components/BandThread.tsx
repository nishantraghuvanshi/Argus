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

export function BandThread({ events }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [events])

  const relevant = events.filter(e => e.event_type !== 'agent_thinking')

  return (
    <div className="panel h-full overflow-hidden flex flex-col">
      <div className="panel-title">💬 Incident Room</div>
      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {relevant.length === 0 && (
          <div className="text-gray-600 text-xs text-center mt-8">
            No incident active
          </div>
        )}
        {relevant.map((e, i) => (
          <div key={i} className="border-l-2 border-gray-700 pl-3">
            <div className="flex items-center gap-2 mb-0.5">
              <span className={`text-xs font-bold ${AGENT_COLORS[e.agent] || 'text-gray-300'}`}>
                {e.agent}
              </span>
              <span className="text-gray-600 text-xs">
                {new Date(e.timestamp).toLocaleTimeString()}
              </span>
            </div>
            <div className="text-xs text-gray-300 font-mono">
              {TYPE_LABELS[e.event_type] || e.event_type}
            </div>
            {e.message && (
              <div className="text-xs text-gray-400 mt-0.5 truncate">{e.message}</div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
