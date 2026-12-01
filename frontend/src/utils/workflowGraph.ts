/**
 * Pure helpers of the workflow canvas: where nodes sit, which ports may
 * connect (only an earlier step's output of the same type), the edges to
 * draw, a fresh step id, and removing a step together with the inputs
 * that pointed at it. The backend checks the definition again; these
 * keep the canvas from offering what it would refuse.
 */

import type { NodeSpec, WorkflowStep } from '@/api/workflowTypes'

export const NODE_WIDTH = 220
export const NODE_GAP_Y = 136
export const ORIGIN = { x: 40, y: 32 }

export interface Edge {
  from:   string
  output: string
  to:     string
  input:  string
}

export function position(step: WorkflowStep, index: number): { x: number; y: number } {
  return { x: step.x ?? ORIGIN.x, y: step.y ?? ORIGIN.y + index * NODE_GAP_Y }
}

export function edges(steps: WorkflowStep[]): Edge[] {
  return steps.flatMap((step) => Object.entries(step.inputs ?? {}).map(([input, source]) => {
    const [from, output] = source.split('.', 2)

    return { from: from ?? '', output: output ?? '', to: step.id, input }
  }))
}

/**
 * Whether `source.output` may feed `target.input`: the source is an
 * earlier step and the types match.
 */
export function canConnect(steps: WorkflowStep[], nodes: Record<string, NodeSpec>, source: string, output: string, target: string, input: string): boolean {
  const from = steps.findIndex((step) => step.id === source)
  const to = steps.findIndex((step) => step.id === target)

  if (from < 0 || to < 0 || from >= to) {
    return false
  }

  const out = nodes[steps[from]!.kind]?.outputs.find((port) => port.name === output)
  const into = nodes[steps[to]!.kind]?.inputs.find((port) => port.name === input)

  return Boolean(out && into && out.type === into.type)
}

export function freshId(steps: WorkflowStep[], kind: string): string {
  const stem = (kind.split('.').pop() ?? 'step').replace(/[^a-z0-9]/g, '').slice(0, 20) || 'step'
  const taken = new Set(steps.map((step) => step.id))

  if (!taken.has(stem)) {
    return stem
  }

  let index = 2

  while (taken.has(`${stem}${index}`)) {
    index += 1
  }

  return `${stem}${index}`
}

export function withoutStep(steps: WorkflowStep[], id: string): WorkflowStep[] {
  return steps.filter((step) => step.id !== id).map((step) => ({
    ...step,
    inputs: Object.fromEntries(Object.entries(step.inputs ?? {}).filter(([, source]) => source.split('.', 1)[0] !== id)),
  }))
}

/**
 * Steps in the order they run: top to bottom by position, which is the
 * order the backend executes, so dragging a node up moves it earlier and
 * inputs that would then point forward are dropped.
 */
export function ordered(steps: WorkflowStep[]): WorkflowStep[] {
  const sorted = steps.map((step, index) => ({ step, at: position(step, index) })).sort((a, b) => a.at.y - b.at.y).map((item) => item.step)
  const seen = new Set<string>()

  return sorted.map((step) => {
    const inputs = Object.fromEntries(Object.entries(step.inputs ?? {}).filter(([, source]) => seen.has(source.split('.', 1)[0] ?? '')))

    seen.add(step.id)

    return { ...step, inputs }
  })
}
