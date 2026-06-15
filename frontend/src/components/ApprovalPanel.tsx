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
  const forensicEvent   = events.findLast(e => e.event_type === 'forensic_report')
  const verdictEvent    = events.findLast(e => e.event_type === 'skeptic_verdict')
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
  // Pull from every pipeline stage so the panel is complete even when
  // GUARDIAN's JSON is sparse.
  const td = (triageEvent?.data   || {}) as Record<string, unknown>
  const id = (intelEvent?.data    || {}) as Record<string, unknown>
  const fd = (forensicEvent?.data || {}) as Record<string, unknown>
  const vd = (verdictEvent?.data  || {}) as Record<string, unknown>
  const pd = (planEvent.data      || {}) as Record<string, unknown>

  const severity  = plain(td.severity  || 'UNKNOWN')
  const actor     = plain(id.threat_actor || '')
  const cve       = plain(id.matched_cve  || '')
  const technique = plain(id.matched_technique || '')
  const attackDesc= plain(id.attack_description || '')
  const reasoning = plain(td.reasoning || '')
  const confidence= td.confidence ? (parseFloat(plain(td.confidence)) * 100).toFixed(0) : null

  const affectedNodes     = plain(fd.affected_nodes || '')
  const affectedCustomers = plain(fd.affected_customers || '')
  const lateralRisk       = Boolean(fd.lateral_movement_risk)
  const timeline          = plain(fd.attack_timeline || '')
  const blastSummary      = plain(fd.blast_radius_summary || '')

  const verdictHolds   = Boolean(vd.attribution_holds)
  const counterEvidence= plain(vd.counter_evidence || '')
  const finalConf      = vd.final_confidence ? (parseFloat(plain(vd.final_confidence)) * 100).toFixed(0) : null

  const risk    = plain(pd.overall_risk || '')
  const summary = plain(pd.human_summary || '')
  const regs    = plain(pd.regulatory_notifications || '')
  const actions = (pd.actions as Array<Record<string, unknown>>) || []

  const sevColor = severity === 'CRITICAL' ? 'text-red-400' : severity === 'HIGH' ? 'text-orange-400' :
                   severity === 'MEDIUM'   ? 'text-yellow-400' : 'text-gray-300'
  const riskBorder = risk === 'HIGH'   ? 'border-red-700 bg-red-950 text-red-300' :
                     risk === 'MEDIUM' ? 'border-yellow-700 bg-yellow-950 text-yellow-300' :
                     risk === 'LOW'    ? 'border-green-700 bg-green-950 text-green-300' :
                                         'border-gray-700 bg-gray-800 text-gray-300'

  const nodeList     = affectedNodes.split(',').map(s => s.trim()).filter(Boolean)
  const customerList = affectedCustomers.split(',').map(s => s.trim()).filter(Boolean)

  return (
    <div className="panel h-full flex flex-col overflow-hidden">
      <div className="panel-title flex items-center gap-2">
        <span className="animate-pulse text-red-500">●</span>
        <span>👤 Action Required</span>
        <span className="font-mono text-gray-600 text-xs ml-auto">{planEvent.incident_id}</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">

        {/* ── TRIAGE SUMMARY ─────────────────────────── */}
        <div className="bg-gray-800 rounded-lg p-2.5">
          <div className="text-gray-400 text-xs font-bold uppercase tracking-wider mb-1.5">🚨 Incident</div>
          <div className="flex flex-wrap gap-1.5 items-center mb-1.5">
            <span className={`text-xs font-bold px-2 py-0.5 rounded ${
              severity === 'CRITICAL' ? 'bg-red-900 text-red-300' :
              severity === 'HIGH'     ? 'bg-orange-900 text-orange-300' :
              severity === 'MEDIUM'   ? 'bg-yellow-900 text-yellow-300' :
                                        'bg-gray-700 text-gray-300'
            }`}>{severity}</span>
            {confidence && <span className="text-gray-500 text-xs">{confidence}% confidence</span>}
            {risk && <span className={`text-xs px-2 py-0.5 rounded border font-bold ${riskBorder}`}>Risk: {risk}</span>}
          </div>
          {reasoning && <p className="text-gray-300 text-xs leading-relaxed">{reasoning}</p>}
        </div>

        {/* ── THREAT INTEL ───────────────────────────── */}
        {(actor || cve || attackDesc) && (
          <div className="bg-gray-800 rounded-lg p-2.5 space-y-1.5">
            <div className="text-gray-400 text-xs font-bold uppercase tracking-wider">🎯 Threat Intelligence</div>
            <div className="flex flex-wrap gap-1.5">
              {actor && actor !== 'UNKNOWN' && (
                <span className="bg-purple-900 text-purple-200 text-xs px-2 py-0.5 rounded">{actor}</span>
              )}
              {cve && cve !== 'NONE' && (
                <span className="bg-red-900 text-red-200 text-xs font-mono px-2 py-0.5 rounded">{cve}</span>
              )}
              {technique && technique !== 'NONE' && (
                <span className="bg-orange-900 text-orange-200 text-xs font-mono px-2 py-0.5 rounded">{technique}</span>
              )}
            </div>
            {verdictEvent && (
              <div className={`text-xs px-2 py-1 rounded ${verdictHolds ? 'bg-green-950 text-green-300' : 'bg-yellow-950 text-yellow-300'}`}>
                SKEPTIC: {verdictHolds ? '✓ Attribution confirmed' : `⚠ Contested${finalConf ? ` (${finalConf}% confidence)` : ''}`}
                {!verdictHolds && counterEvidence && <div className="text-gray-400 mt-0.5 line-clamp-1">{counterEvidence}</div>}
              </div>
            )}
            {attackDesc && <p className="text-gray-400 text-xs leading-relaxed">{attackDesc}</p>}
          </div>
        )}

        {/* ── BLAST RADIUS ───────────────────────────── */}
        {(nodeList.length > 0 || customerList.length > 0 || blastSummary) && (
          <div className="bg-gray-800 rounded-lg p-2.5 space-y-1.5">
            <div className="text-gray-400 text-xs font-bold uppercase tracking-wider">🗺️ Blast Radius</div>
            {nodeList.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {nodeList.map((n, i) => (
                  <span key={i} className="bg-red-950 text-red-300 border border-red-800 text-xs font-mono px-1.5 py-0.5 rounded">{n}</span>
                ))}
              </div>
            )}
            {customerList.length > 0 && (
              <div className="text-xs text-gray-300">
                <span className="text-gray-500">Customers: </span>{customerList.join(', ')}
              </div>
            )}
            {lateralRisk && (
              <div className="text-red-400 text-xs font-bold">⚠ Lateral movement risk</div>
            )}
            {blastSummary && <p className="text-gray-400 text-xs leading-relaxed">{blastSummary}</p>}
            {timeline && <p className="text-gray-500 text-xs leading-relaxed">{timeline}</p>}
          </div>
        )}

        {/* ── CONTAINMENT PLAN ───────────────────────── */}
        <div className="bg-blue-950 border border-blue-800 rounded-lg p-2.5 space-y-1.5">
          <div className="text-blue-300 text-xs font-bold uppercase tracking-wider">🛡️ Containment Plan</div>
          {summary
            ? <p className="text-blue-100 text-xs leading-relaxed">{summary}</p>
            : <p className="text-blue-300 text-xs italic opacity-70">Contain and isolate affected nodes, re-route active workloads to clean infrastructure.</p>
          }
          {actions.length > 0 && (
            <div className="space-y-1 pt-1">
              {actions.map((a, i) => (
                <div key={i} className="flex items-start gap-2 text-xs">
                  <span className={`px-1.5 py-0.5 rounded text-xs font-bold flex-shrink-0 ${
                    a.tier === 'T2' ? 'bg-red-900 text-red-300' :
                    a.tier === 'T1' ? 'bg-orange-900 text-orange-300' :
                                      'bg-green-900 text-green-300'
                  }`}>{plain(a.tier)}</span>
                  <span className="text-blue-200 leading-relaxed">{plain(a.description)}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* ── REGULATORY ─────────────────────────────── */}
        {regs && (
          <div className="bg-yellow-950 border border-yellow-800 rounded p-2">
            <div className="text-yellow-400 text-xs font-bold mb-1">⚖️ Regulatory</div>
            <div className="text-yellow-200 text-xs leading-relaxed">{regs}</div>
          </div>
        )}

      </div>

      {/* Decision buttons */}
      <div className="flex gap-2 mt-2.5">
        <button
          onClick={() => handleDecision('APPROVE')}
          disabled={loading}
          className="flex-1 bg-green-700 hover:bg-green-600 disabled:opacity-50 text-white text-sm font-bold py-2.5 rounded-lg transition-colors"
        >
          {loading ? '⏳ Sending…' : '✅ Approve'}
        </button>
        <button
          onClick={() => handleDecision('REJECT')}
          disabled={loading}
          className="flex-1 bg-red-800 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-bold py-2.5 rounded-lg transition-colors"
        >
          {loading ? '⏳ Sending…' : '❌ Reject'}
        </button>
      </div>
    </div>
  )
}
