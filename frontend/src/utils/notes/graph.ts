/**
 * The notes graph as the view draws it: which nodes and edges survive the
 * filters (kinds shown, objects without notes, search), how big each node
 * is (by how many references touch it) and who neighbours whom, for
 * focus on hover.
 */

import type { NoteGraph, NoteGraphNode, NoteLinkKind } from '@/api/notesTypes'

export interface GraphFilters {
  kinds:   Set<NoteLinkKind>
  orphans: boolean
  search:  string
}

export interface GraphPoint extends NoteGraphNode {
  degree: number
  radius: number
  match:  boolean
  x?:     number
  y?:     number
  vx?:    number
  vy?:    number
  fx?:    number | null
  fy?:    number | null
}

export interface GraphLine {
  source: string | GraphPoint
  target: string | GraphPoint
}

export interface GraphView {
  points:     GraphPoint[]
  lines:      GraphLine[]
  neighbours: Map<string, Set<string>>
  counts:     Partial<Record<NoteLinkKind, number>>
}

/**
 * Radius of a node: notes start a little larger than objects, and both
 * grow with the square root of their references, capped.
 */
export function radiusFor(kind: NoteLinkKind, degree: number): number {
  return Math.min(16, (kind === 'note' ? 4.5 : 3.5) + Math.sqrt(degree) * 1.8)
}

/**
 * Apply the filters to the graph from the backend.
 *
 * Kinds turned off disappear with their edges. Notes without any
 * reference are "orphans" and are hidden unless asked for. A search marks
 * matching nodes (case-insensitive, on the label) without hiding the rest,
 * so the context stays visible.
 */
export function buildGraph(graph: NoteGraph, filters: GraphFilters): GraphView {
  const counts: Partial<Record<NoteLinkKind, number>> = {}

  for (const node of graph.nodes) {
    counts[node.kind] = (counts[node.kind] ?? 0) + 1
  }

  const shown = new Map(graph.nodes.filter((node) => filters.kinds.has(node.kind)).map((node) => [node.key, node]))
  const edges = graph.edges.filter((edge) => edge.source !== edge.target && shown.has(edge.source) && shown.has(edge.target))
  const neighbours = new Map<string, Set<string>>()

  for (const edge of edges) {
    neighbours.set(edge.source, (neighbours.get(edge.source) ?? new Set()).add(edge.target))
    neighbours.set(edge.target, (neighbours.get(edge.target) ?? new Set()).add(edge.source))
  }

  const needle = filters.search.trim().toLowerCase()

  const points = [...shown.values()]
    .filter((node) => filters.orphans || neighbours.has(node.key))
    .map<GraphPoint>((node) => {
      const degree = neighbours.get(node.key)?.size ?? 0

      return { ...node, degree, radius: radiusFor(node.kind, degree), match: Boolean(needle) && node.label.toLowerCase().includes(needle) }
    })

  return { points, lines: edges.map((edge) => ({ ...edge })), neighbours, counts }
}

/**
 * The key of a line end, whether the simulation has replaced it with its
 * node yet or not.
 */
export function endKey(end: string | GraphPoint): string {
  return typeof end === 'string' ? end : end.key
}
