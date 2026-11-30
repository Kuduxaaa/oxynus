import { describe, expect, it } from 'vitest'
import type { AssetGraph, AssetGraphNode } from '@/api/assetTypes'
import { buildAssetGraph, colourOfNode, legendOf } from '../assets/graph'

function node(id: string, over: Partial<AssetGraphNode> = {}): AssetGraphNode {
  return { id, kind: 'asset', object_id: 1, label: id, level: 0, group: null, type: 'subdomain', review: 'accepted', scope: 'in', active: true, confidence: 1, finding_count: 0, degree: null, severity: null, status: null, missing: false, ...over }
}

function edge(source: string, target: string) {
  return { id: `${source}-${target}`, source, target, relation: 'hosts', origin: 'derived', sources: {}, confidence: 1, observation_count: 1, first_seen_at: '', last_seen_at: '' }
}

const GRAPH: AssetGraph = {
  focus: null, depth: 1, truncated: false, omitted_edges: 0, node_limit: 500, groups: [],
  nodes: [node('a', { label: 'api.app.test' }), node('b', { type: 'service', label: 'api.app.test:443/tcp' }), node('f', { kind: 'finding', type: null, label: 'XSS' }), node('x', { review: 'ignored', label: 'old.app.test' })],
  edges: [edge('a', 'b'), edge('b', 'f'), edge('a', 'gone'), edge('a', 'a')],
}

describe('asset graph', () => {
  it('keeps edges between present nodes and sizes nodes by degree', () => {
    const view = buildAssetGraph(GRAPH, '')

    expect(view.lines).toHaveLength(2)
    expect(view.points.find((point) => point.key === 'b')?.degree).toBe(2)
    expect([...(view.neighbours.get('b') ?? [])].sort()).toEqual(['a', 'f'])
  })

  it('marks search matches and dims ignored assets', () => {
    const view = buildAssetGraph(GRAPH, 'API.app')

    expect(view.points.filter((point) => point.match).map((point) => point.key)).toEqual(['a', 'b'])
    expect(view.points.find((point) => point.key === 'x')?.exists).toBe(false)
  })

  it('colours by what a node is and lists the legend once per kind', () => {
    expect(colourOfNode(GRAPH.nodes[2]!)).toBe('--accent')
    expect(legendOf(GRAPH).map((item) => item.label)).toEqual(['subdomain', 'service', 'finding'])
  })
})

describe('graph layouts', () => {
  it('places group centres in a stable order on a circle', async () => {
    const { groupCentres } = await import('@/composables/useForceGraph')
    const centres = groupCentres(['b.test', 'a.test', 'b.test'])

    expect([...centres.keys()]).toEqual(['a.test', 'b.test'])
    expect(centres.get('a.test')).toEqual({ x: 60, y: 0 })
    expect(groupCentres(['only']).get('only')).toEqual({ x: 0, y: 0 })
  })
})

describe('edge details', () => {
  it('lists a node\'s relations with direction and peer, strongest first', async () => {
    const { edgesOf } = await import('../assets/graph')
    const result = edgesOf(GRAPH, 'b', 1)

    expect(result.lines[0]).toMatchObject({ relation: 'hosts', peer: 'api.app.test', direction: 'in' })
    expect(result.more).toBe(1)
  })
})
