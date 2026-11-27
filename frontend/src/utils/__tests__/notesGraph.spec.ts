import { describe, expect, it } from 'vitest'
import type { NoteGraph, NoteLinkKind } from '@/api/notesTypes'
import { buildGraph, endKey, radiusFor } from '../notes/graph'

const GRAPH: NoteGraph = {
  nodes: [
    { key: 'note:1', kind: 'note', id: 1, label: 'Login bypass', exists: true },
    { key: 'note:2', kind: 'note', id: 2, label: 'Lonely idea', exists: true },
    { key: 'finding:7', kind: 'finding', id: 7, label: 'IDOR on /api/users', exists: true },
    { key: 'flow:9', kind: 'flow', id: 9, label: 'POST /login', exists: false },
  ],
  edges: [
    { source: 'note:1', target: 'finding:7' },
    { source: 'note:1', target: 'flow:9' },
    { source: 'note:1', target: 'note:1' },
  ],
  truncated: false,
}

const ALL = new Set<NoteLinkKind>(['note', 'finding', 'flow'])

describe('buildGraph', () => {
  it('keeps every shown node and its edges, dropping self links', () => {
    const view = buildGraph(GRAPH, { kinds: ALL, orphans: true, search: '' })

    expect(view.points.map((point) => point.key)).toEqual(['note:1', 'note:2', 'finding:7', 'flow:9'])
    expect(view.lines).toHaveLength(2)
    expect(view.points.find((point) => point.key === 'note:1')?.degree).toBe(2)
    expect(view.counts).toEqual({ note: 2, finding: 1, flow: 1 })
  })

  it('hides unlinked notes when asked', () => {
    const view = buildGraph(GRAPH, { kinds: ALL, orphans: false, search: '' })

    expect(view.points.map((point) => point.key)).not.toContain('note:2')
  })

  it('drops a hidden kind with its edges', () => {
    const view = buildGraph(GRAPH, { kinds: new Set<NoteLinkKind>(['note', 'finding']), orphans: false, search: '' })

    expect(view.points.map((point) => point.key)).toEqual(['note:1', 'finding:7'])
    expect(view.lines).toEqual([{ source: 'note:1', target: 'finding:7' }])
    expect(view.neighbours.get('note:1')).toEqual(new Set(['finding:7']))
  })

  it('marks search matches without hiding the rest', () => {
    const view = buildGraph(GRAPH, { kinds: ALL, orphans: true, search: 'LOGIN' })

    expect(view.points.filter((point) => point.match).map((point) => point.key)).toEqual(['note:1', 'flow:9'])
    expect(view.points).toHaveLength(4)
  })
})

describe('radiusFor and endKey', () => {
  it('grows with links, capped, notes a little larger', () => {
    expect(radiusFor('note', 0)).toBeGreaterThan(radiusFor('flow', 0))
    expect(radiusFor('note', 9)).toBeGreaterThan(radiusFor('note', 1))
    expect(radiusFor('note', 10_000)).toBe(16)
  })

  it('reads a key from a string or a node', () => {
    expect(endKey('note:1')).toBe('note:1')
    expect(endKey({ ...GRAPH.nodes[0]!, degree: 0, radius: 4, match: false })).toBe('note:1')
  })
})
