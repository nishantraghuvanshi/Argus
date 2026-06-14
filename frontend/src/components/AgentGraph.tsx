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
const EDGES_BY_TYPE: Record<string, [string, string]> = {
  triage_report:    ['IRIS',    'SENTINEL'],
  threat_intel:     ['PHANTOM', 'SENTINEL'],
  skeptic_verdict:  ['SKEPTIC', 'SENTINEL'],
  forensic_report:  ['ORACLE',  'SENTINEL'],
  containment_plan: ['GUARDIAN','SENTINEL'],
}
const ROUTING_BY_TYPE: Record<string, [string, string]> = {
  triage_report:    ['SENTINEL', 'PHANTOM'],
  threat_intel:     ['SENTINEL', 'SKEPTIC'],
  skeptic_verdict:  ['SENTINEL', 'ORACLE'],
  forensic_report:  ['SENTINEL', 'GUARDIAN'],
}

const NODE_POSITIONS: Record<string, { x: number; y: number }> = {
  SENTINEL: { x: 220, y: 10  },
  IRIS:     { x: 10,  y: 155 },
  PHANTOM:  { x: 110, y: 155 },
  SKEPTIC:  { x: 210, y: 155 },
  ORACLE:   { x: 310, y: 155 },
  GUARDIAN: { x: 410, y: 155 },
}

export function AgentGraph({ events }: Props) {
  const activeAgents = useMemo(() => {
    const set = new Set<string>()
    events.forEach(e => {
      set.add(e.agent)
      if (e.event_type === 'human_approval_required') set.add('HUMAN')
    })
    return set
  }, [events])

  const activeEdges = useMemo(() => {
    const edges = new Set<string>()
    events.forEach(e => {
      const reportEdge = EDGES_BY_TYPE[e.event_type]
      if (reportEdge) edges.add(`${reportEdge[0]}-${reportEdge[1]}`)
      const routingEdge = ROUTING_BY_TYPE[e.event_type]
      if (routingEdge) edges.add(`${routingEdge[0]}-${routingEdge[1]}`)
    })
    return edges
  }, [events])

  const nodes: Node[] = AGENT_ORDER.map(id => ({
    id,
    position: NODE_POSITIONS[id],
    data: { label: id },
    style: {
      background: activeAgents.has(id) ? '#1d4ed8' : '#1f2937',
      border: activeAgents.has(id) ? '2px solid #3b82f6' : '1px solid #374151',
      color: '#f1f5f9',
      borderRadius: 8,
      fontSize: 11,
      fontWeight: 'bold',
      padding: '6px 12px',
      width: 90,
      textAlign: 'center',
    },
  }))

  const edges: Edge[] = [
    ['SENTINEL','IRIS'], ['SENTINEL','PHANTOM'],
    ['SENTINEL','SKEPTIC'], ['SENTINEL','ORACLE'], ['SENTINEL','GUARDIAN'],
    ['IRIS','SENTINEL'], ['PHANTOM','SENTINEL'],
    ['SKEPTIC','SENTINEL'], ['ORACLE','SENTINEL'], ['GUARDIAN','SENTINEL'],
  ].map(([s, t]) => {
    const key = `${s}-${t}`
    const active = activeEdges.has(key)
    return {
      id: key,
      source: s,
      target: t,
      animated: active,
      style: { stroke: active ? '#3b82f6' : '#374151', strokeWidth: active ? 2 : 1 },
      markerEnd: { type: MarkerType.ArrowClosed, color: active ? '#3b82f6' : '#374151' },
    }
  })

  return (
    <div className="panel h-full">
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
