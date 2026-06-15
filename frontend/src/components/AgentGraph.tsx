import { useMemo } from 'react'
import ReactFlow, {
  Background,
  type Node,
  type Edge,
  MarkerType,
} from 'reactflow'
import 'reactflow/dist/style.css'
import type { DashboardEvent } from '../hooks/useSSE'

interface Props { events: DashboardEvent[] }

const AGENT_ORDER = ['SENTINEL', 'IRIS', 'PHANTOM', 'SKEPTIC', 'ORACLE', 'GUARDIAN']

// Which event type signals that agent → SENTINEL (response edges)
const EDGES_BY_TYPE: Record<string, [string, string]> = {
  triage_report:    ['IRIS',    'SENTINEL'],
  threat_intel:     ['PHANTOM', 'SENTINEL'],
  skeptic_verdict:  ['SKEPTIC', 'SENTINEL'],
  forensic_report:  ['ORACLE',  'SENTINEL'],
  containment_plan: ['GUARDIAN','SENTINEL'],
  execution_report: ['GUARDIAN','SENTINEL'],
}

// Which event type signals SENTINEL → agent (routing edges)
const ROUTING_BY_TYPE: Record<string, [string, string]> = {
  triage_report:    ['SENTINEL', 'PHANTOM'],
  threat_intel:     ['SENTINEL', 'SKEPTIC'],
  skeptic_verdict:  ['SENTINEL', 'ORACLE'],
  forensic_report:  ['SENTINEL', 'GUARDIAN'],
  approved:         ['SENTINEL', 'GUARDIAN'],
}

const NODE_POSITIONS: Record<string, { x: number; y: number }> = {
  SENTINEL: { x: 220, y: 10  },
  IRIS:     { x: 10,  y: 155 },
  PHANTOM:  { x: 110, y: 155 },
  SKEPTIC:  { x: 210, y: 155 },
  ORACLE:   { x: 310, y: 155 },
  GUARDIAN: { x: 410, y: 155 },
}

// Agent role subtitles shown under the name in the node
const AGENT_ROLES: Record<string, string> = {
  SENTINEL: 'Orchestrator',
  IRIS:     'Triage',
  PHANTOM:  'Threat Intel',
  SKEPTIC:  'Challenger',
  ORACLE:   'Forensics',
  GUARDIAN: 'Containment',
}

// CSS keyframes injected once for the processing glow pulse
const PULSE_STYLE = `
  @keyframes argus-glow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(249,115,22,0.8); }
    50%       { box-shadow: 0 0 0 8px rgba(249,115,22,0); }
  }
  .argus-processing { animation: argus-glow 1s ease-in-out infinite !important; }
`

export function AgentGraph({ events }: Props) {

  // Agents that have already responded (done = blue)
  const doneAgents = useMemo(() => {
    const set = new Set<string>()
    events.forEach(e => set.add(e.agent))
    return set
  }, [events])

  // Agent currently computing a response (processing = orange pulsing).
  // Derived from the event state machine: an agent is processing when
  // the step that triggers it has arrived but its own report has not.
  const processingAgent = useMemo((): string | null => {
    const has = (type: string) => events.some(e => e.event_type === type)
    const isFP = events.some(e => e.event_type === 'triage_report' && Boolean(e.data?.false_positive))

    if (has('approved') && !has('execution_report'))   return 'GUARDIAN'  // execution mode
    if (has('forensic_report') && !has('containment_plan')) return 'GUARDIAN'
    if (has('skeptic_verdict') && !has('forensic_report'))  return 'ORACLE'
    if (has('threat_intel')    && !has('skeptic_verdict'))  return 'SKEPTIC'
    if (has('triage_report') && !isFP && !has('threat_intel')) return 'PHANTOM'
    if (has('alert_received')  && !has('triage_report'))    return 'IRIS'
    return null
  }, [events])

  // Historical edges (blue animated — full pipeline trail)
  const activeEdges = useMemo(() => {
    const edges = new Set<string>()
    events.forEach(e => {
      const re = EDGES_BY_TYPE[e.event_type]
      if (re) edges.add(`${re[0]}-${re[1]}`)
      const rt = ROUTING_BY_TYPE[e.event_type]
      if (rt) edges.add(`${rt[0]}-${rt[1]}`)
    })
    return edges
  }, [events])

  // Current live edge — SENTINEL → processingAgent (orange)
  const liveEdge = processingAgent ? `SENTINEL-${processingAgent}` : null

  const nodes: Node[] = AGENT_ORDER.map(id => {
    const isProcessing = processingAgent === id
    const isDone       = doneAgents.has(id) && !isProcessing

    return {
      id,
      position: NODE_POSITIONS[id],
      className: isProcessing ? 'argus-processing' : '',
      data: {
        label: (
          <div style={{ lineHeight: 1.3 }}>
            <div style={{ fontSize: 11, fontWeight: 'bold' }}>{id}</div>
            <div style={{ fontSize: 9, opacity: 0.6, fontWeight: 'normal' }}>
              {isProcessing ? '⟳ computing…' : AGENT_ROLES[id]}
            </div>
          </div>
        ),
      },
      style: {
        background: isProcessing ? '#431407'
                  : isDone       ? '#1d4ed8'
                  :                '#1f2937',
        border: isProcessing ? '2px solid #f97316'
              : isDone       ? '2px solid #3b82f6'
              :                '1px solid #374151',
        color: '#f1f5f9',
        borderRadius: 8,
        padding: '5px 10px',
        width: 92,
        textAlign: 'center' as const,
      },
    }
  })

  const edges: Edge[] = [
    ['SENTINEL','IRIS'], ['SENTINEL','PHANTOM'],
    ['SENTINEL','SKEPTIC'], ['SENTINEL','ORACLE'], ['SENTINEL','GUARDIAN'],
    ['IRIS','SENTINEL'], ['PHANTOM','SENTINEL'],
    ['SKEPTIC','SENTINEL'], ['ORACLE','SENTINEL'], ['GUARDIAN','SENTINEL'],
  ].map(([s, t]) => {
    const key      = `${s}-${t}`
    const isLive   = key === liveEdge
    const isActive = activeEdges.has(key)
    const color    = isLive   ? '#f97316'   // orange — currently routing
                  : isActive  ? '#3b82f6'   // blue — historical
                  :             '#374151'   // grey — idle
    return {
      id: key,
      source: s,
      target: t,
      animated: isLive || isActive,
      style: { stroke: color, strokeWidth: isLive || isActive ? 2 : 1 },
      markerEnd: { type: MarkerType.ArrowClosed, color },
    }
  })

  return (
    <div className="panel h-full">
      <style>{PULSE_STYLE}</style>
      <div className="panel-title">⚡ Agent Coordination</div>
      <div style={{ height: 'calc(100% - 28px)', background: '#111827', borderRadius: 6 }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable={false}
          panOnDrag={false}
          zoomOnScroll={false}
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#1f2937" gap={16} />
        </ReactFlow>
      </div>
    </div>
  )
}
