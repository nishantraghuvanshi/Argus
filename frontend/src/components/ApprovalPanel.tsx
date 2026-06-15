import { useState } from 'react'
import axios from 'axios'
import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

const API_BASE: string = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

function plain(text: unknown): string {
  return String(text || '').trim()
}

export function ApprovalPanel({ events }: Props) {
  // loading stays true after a successful POST until the SSE resolved event
  // arrives and re-renders the panel — prevents a brief button flicker.
  const [loading, setLoading] = useState(false)

  const planEvent       = events.findLast(e => e.event_type === 'containment_plan' || e.event_type === 'human_approval_required')
  const triageEvent     = events.findLast(e => e.event_type === 'triage_report')
  const intelEvent      = events.findLast(e => e.event_type === 'threat_intel')
  const resolution      = events.findLast(e => e.event_type === 'approved' || e.event_type === 'rejected')
  const executionReport = events.findLast(e => e.event_type === 'execution_report')

  const handleDecision = async (decision: 'APPROVE' | 'REJECT') => {
    if (!planEvent) return
    setLoading(true)
    try {
      await axios.post(`${API_BASE}/approve`, {
        incident_id: planEvent.incident_id,
        decision,
      })
      // Keep loading=true — the incoming SSE approved/rejected event will
      // transition the panel to the post-decision screen, hiding the buttons.
    } catch (err) {
      console.error('Approval failed', err)
      setLoading(false)  // only reset on error so the user can retry
    }
  }

  // ── Post-decision screens ─────────────────────────────────────────────────
  if (resolution) {
    const isApproved = resolution.event_type === 'approved'
    const execData   = executionReport?.data as Record<string, unknown> | undefined

    // INCIDENT CLOSED — GUARDIAN reported execution complete
    if (isApproved && executionReport) {
      const actionsExecuted = (execData?.actions_executed as string[]) || []
      return (
        <div className="panel h-full flex flex-col overflow-hidden">
          <div className="panel-title flex items-center gap-2">
            <span className="text-green-400">🔒</span>
            <span>INCIDENT CLOSED</span>
            <span className="font-mono text-gray-600 text-xs ml-auto">{executionReport.incident_id}</span>
          </div>
          <div className="flex-1 overflow-y-auto space-y-3 pr-1">
            <div className="bg-green-950 border border-green-700 rounded-lg p-3 text-center">
              <div className="text-green-400 font-bold text-sm mb-1">CONTAINED</div>
              <div className="text-green-200 text-xs leading-relaxed">{plain(execData?.summary)}</div>
            </div>
            {actionsExecuted.length > 0 && (
              <div>
                <div className="text-gray-400 text-xs font-bold uppercase tracking-wider mb-1">Actions Executed</div>
                <div className="space-y-1">
                  {actionsExecuted.map((a, i) => (
                    <div key={i} className="flex items-start gap-2 text-xs text-gray-300">
                      <span className="text-green-500 flex-shrink-0 mt-0.5">✓</span>
                      <span>{a}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {!!execData?.regulatory_notifications_sent && (
              <div className="bg-yellow-950 border border-yellow-800 rounded p-2">
                <div className="text-yellow-400 text-xs font-bold mb-1">⚖️ Regulatory Notifications</div>
                <div className="text-yellow-200 text-xs">{plain(execData.regulatory_notifications_sent)}</div>
              </div>
            )}
            {!!execData?.nodes_isolated && (
              <div className="text-gray-400 text-xs">
                <span className="font-bold">Nodes isolated: </span>
                <span className="font-mono text-red-300">{plain(execData.nodes_isolated)}</span>
              </div>
            )}
          </div>
        </div>
      )
    }

    // APPROVED — waiting for GUARDIAN execution report
    if (isApproved) {
      return (
        <div className="panel h-full flex flex-col items-center justify-center gap-3">
          <div className="panel-title w-full text-center">👤 Analyst Decision</div>
          <div className="text-3xl animate-pulse">⚡</div>
          <div className="text-green-400 font-bold text-sm">Containment Authorised</div>
          <div className="text-gray-400 text-xs text-center">
            GUARDIAN is executing the containment plan…
          </div>
          <div className="text-gray-600 text-xs font-mono">{planEvent?.incident_id}</div>
        </div>
      )
    }

    // REJECTED
    return (
      <div className="panel h-full flex flex-col items-center justify-center gap-3">
        <div className="panel-title w-full text-center">👤 Analyst Decision</div>
        <div className="text-5xl">❌</div>
        <div className="text-red-400 font-bold text-base">Plan Rejected</div>
        <div className="text-gray-400 text-xs text-center">
          Threat remains active. A new containment plan is needed.
        </div>
        <div className="text-gray-600 text-xs font-mono">{planEvent?.incident_id}</div>
      </div>
    )
  }

  // ── Waiting screen ────────────────────────────────────────────────────────
  if (!planEvent) {
    return (
      <div className="panel h-full flex flex-col">
        <div className="panel-title">👤 Human Approval</div>
        <div className="flex-1 flex flex-col items-center justify-center gap-2">
          <div className="text-3xl text-gray-700">🔒</div>
          <div className="text-gray-500 text-xs text-center">
            Waiting for agents to complete investigation…
          </div>
          <div className="text-gray-700 text-xs text-center">
            APPROVE / REJECT buttons appear once<br />GUARDIAN submits a containment plan.
          </div>
        </div>
      </div>
    )
  }

  // ── Active approval screen ────────────────────────────────────────────────
  const d        = planEvent.data as Record<string, unknown>
  const severity = plain((triageEvent?.data as Record<string, unknown>)?.severity || 'CRITICAL')
  const actor    = plain((intelEvent?.data  as Record<string, unknown>)?.threat_actor || 'Unknown threat actor')
  const cve      = plain((intelEvent?.data  as Record<string, unknown>)?.matched_cve  || '')
  const risk     = plain(d.overall_risk)
  const summary  = plain(d.human_summary)
  const regs     = plain(d.regulatory_notifications)
  const actions  = (d.actions as Array<Record<string, unknown>>) || []

  const riskColor = risk === 'HIGH'   ? 'text-red-400 bg-red-950 border-red-800' :
                    risk === 'MEDIUM' ? 'text-yellow-400 bg-yellow-950 border-yellow-800' :
                                        'text-green-400 bg-green-950 border-green-800'

  return (
    <div className="panel h-full flex flex-col overflow-hidden">
      <div className="panel-title flex items-center gap-2">
        <span className="animate-pulse text-red-500">●</span>
        <span>👤 Action Required</span>
        <span className="font-mono text-gray-600 text-xs ml-auto">{planEvent.incident_id}</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-3 pr-1">

        {/* What happened */}
        <div className="bg-gray-800 rounded-lg p-3">
          <div className="text-gray-400 text-xs font-bold uppercase tracking-wider mb-1">🚨 What Happened</div>
          <div className="text-white text-xs leading-relaxed">
            A <span className="text-red-400 font-bold">{severity}</span> security incident was detected.
            {actor !== 'UNKNOWN' && actor !== 'Unknown threat actor' && (
              <> Likely attacker: <span className="text-orange-400 font-bold">{actor}</span>.</>
            )}
            {cve && cve !== 'NONE' && (
              <> Matched vulnerability: <span className="text-yellow-400 font-mono">{cve}</span>.</>
            )}
          </div>
          {!!(triageEvent?.data as Record<string, unknown>)?.reasoning && (
            <div className="text-gray-400 text-xs mt-1 leading-relaxed">
              {plain((triageEvent!.data as Record<string, unknown>).reasoning)}
            </div>
          )}
        </div>

        {/* Proposed response */}
        {summary && (
          <div className="bg-blue-950 border border-blue-800 rounded-lg p-3">
            <div className="text-blue-300 text-xs font-bold uppercase tracking-wider mb-1">🛡️ Proposed Response</div>
            <div className="text-blue-100 text-xs leading-relaxed">{summary}</div>
          </div>
        )}

        {/* Actions */}
        {actions.length > 0 && (
          <div>
            <div className="text-gray-400 text-xs font-bold uppercase tracking-wider mb-1">📋 Actions</div>
            <div className="space-y-1">
              {actions.map((a, i) => (
                <div key={i} className="flex items-start gap-2 text-xs">
                  <span className={`px-1.5 py-0.5 rounded text-xs font-bold flex-shrink-0 ${
                    a.tier === 'T2' ? 'bg-red-900 text-red-300' :
                    a.tier === 'T1' ? 'bg-orange-900 text-orange-300' :
                                      'bg-green-900 text-green-300'
                  }`}>{plain(a.tier)}</span>
                  <span className="text-gray-300 leading-relaxed">{plain(a.description)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Risk + Regulatory */}
        <div className="flex gap-2">
          <div className={`flex-shrink-0 px-3 py-1 rounded border text-xs font-bold ${riskColor}`}>
            Risk: {risk}
          </div>
        </div>
        {regs && (
          <div className="bg-yellow-950 border border-yellow-800 rounded p-2">
            <div className="text-yellow-400 text-xs font-bold mb-1">⚖️ Legal / Regulatory</div>
            <div className="text-yellow-200 text-xs leading-relaxed">{regs}</div>
          </div>
        )}
      </div>

      {/* Decision buttons */}
      <div className="flex gap-2 mt-3">
        <button
          onClick={() => handleDecision('APPROVE')}
          disabled={loading}
          className="flex-1 bg-green-700 hover:bg-green-600 disabled:opacity-50 text-white text-sm font-bold py-3 rounded-lg transition-colors"
        >
          {loading ? '⏳ Sending…' : '✅ Approve Containment'}
        </button>
        <button
          onClick={() => handleDecision('REJECT')}
          disabled={loading}
          className="flex-1 bg-red-800 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-bold py-3 rounded-lg transition-colors"
        >
          {loading ? '⏳ Sending…' : '❌ Reject Plan'}
        </button>
      </div>
    </div>
  )
}
