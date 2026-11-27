/**
 * Run a chain of steps and keep an undo/redo history of chain edits.
 * A failing step shows its error; the steps after it are not run.
 */

import { operation, type OperationId } from './operations'

export interface ChainStep {
  key: number
  op:  OperationId
}

export interface StepResult {
  output: Uint8Array | null
  error:  string | null
}

export interface ChainState {
  input: string
  steps: ChainStep[]
}

export interface History {
  past:   ChainState[]
  future: ChainState[]
}

export const HISTORY_LIMIT = 100

/**
 * Apply each step to the previous output; stop at the first error.
 */
export async function runChain(input: Uint8Array, steps: ChainStep[]): Promise<StepResult[]> {
  const results: StepResult[] = []

  let current: Uint8Array | null = input

  for (const step of steps) {
    if (current === null) {
      results.push({ output: null, error: null })

      continue
    }

    try {
      current = await operation(step.op).run(current)
      results.push({ output: current, error: null })
    } catch (error) {
      results.push({ output: null, error: error instanceof Error ? error.message : String(error) })
      current = null
    }
  }

  return results
}

/**
 * Record `previous` before a change; a new change clears redo.
 */
export function record(history: History, previous: ChainState): History {
  return { past: [...history.past, previous].slice(-HISTORY_LIMIT), future: [] }
}

/**
 * Step back: the state to show and the history after it.
 */
export function undo(history: History, current: ChainState): { state: ChainState; history: History } | null {
  const previous = history.past[history.past.length - 1]

  if (!previous) {
    return null
  }

  return { state: previous, history: { past: history.past.slice(0, -1), future: [current, ...history.future] } }
}

export function redo(history: History, current: ChainState): { state: ChainState; history: History } | null {
  const next = history.future[0]

  if (!next) {
    return null
  }

  return { state: next, history: { past: [...history.past, current], future: history.future.slice(1) } }
}

/**
 * Whether a value looks like a raw HTTP request that Repeater can open.
 */
export function looksLikeRequest(text: string): boolean {
  return /^[A-Z]{3,10} \S+ HTTP\/\d(\.\d)?\r?\n/.test(text.trimStart())
}
