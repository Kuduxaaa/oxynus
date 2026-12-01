import { describe, expect, it } from 'vitest'
import type { NodeSpec, WorkflowStep } from '@/api/workflowTypes'
import { canConnect, edges, freshId, ordered, withoutStep } from '@/utils/workflowGraph'

const NODES: Record<string, NodeSpec> = {
  'findings.select': { kind: 'findings.select', title: 'Select', category: 'ingest', description: '', inputs: [], outputs: [{ name: 'findings', type: 'findings' }], params: {}, writes: false, risk: 'safe', attended: false },
  'findings.summarize': { kind: 'findings.summarize', title: 'Summarize', category: 'analyze', description: '', inputs: [{ name: 'findings', type: 'findings' }], outputs: [{ name: 'count', type: 'count' }, { name: 'text', type: 'text' }], params: {}, writes: false, risk: 'safe', attended: false },
  notify: { kind: 'notify', title: 'Notify', category: 'notify', description: '', inputs: [{ name: 'text', type: 'text', optional: true }], outputs: [], params: {}, writes: true, risk: 'safe', attended: false },
}

const STEPS: WorkflowStep[] = [
  { id: 'select', kind: 'findings.select', y: 0 },
  { id: 'summarize', kind: 'findings.summarize', inputs: { findings: 'select.findings' }, y: 100 },
  { id: 'notify', kind: 'notify', inputs: { text: 'summarize.text' }, y: 200 },
]

describe('workflow graph', () => {
  it('connects only earlier outputs of the same type', () => {
    expect(canConnect(STEPS, NODES, 'select', 'findings', 'summarize', 'findings')).toBe(true)
    expect(canConnect(STEPS, NODES, 'summarize', 'count', 'notify', 'text')).toBe(false)
    expect(canConnect(STEPS, NODES, 'summarize', 'text', 'notify', 'text')).toBe(true)
    expect(canConnect(STEPS, NODES, 'notify', 'text', 'summarize', 'findings')).toBe(false)
  })

  it('lists edges, makes fresh ids and removes a step with its wires', () => {
    expect(edges(STEPS)).toEqual([
      { from: 'select', output: 'findings', to: 'summarize', input: 'findings' },
      { from: 'summarize', output: 'text', to: 'notify', input: 'text' },
    ])
    expect(freshId(STEPS, 'findings.select')).toBe('select2')
    expect(freshId(STEPS, 'report.create')).toBe('create')
    expect(withoutStep(STEPS, 'summarize').find((step) => step.id === 'notify')?.inputs).toEqual({})
  })

  it('orders by position and drops inputs that would point forward', () => {
    const moved = ordered([{ ...STEPS[0]!, y: 300 }, STEPS[1]!, STEPS[2]!])

    expect(moved.map((step) => step.id)).toEqual(['summarize', 'notify', 'select'])
    expect(moved[0]!.inputs).toEqual({})
    expect(moved[1]!.inputs).toEqual({ text: 'summarize.text' })
  })
})
