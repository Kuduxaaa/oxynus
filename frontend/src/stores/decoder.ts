/**
 * Decoder state: the input, the chain of steps and the undo/redo history
 * of chain edits. Kept in memory only, never in localStorage: decoded
 * values often hold tokens and secrets. Everything runs in the browser.
 *
 * `open` loads text from any tool and bumps `focusTick`, which the proxy
 * page watches to switch to the Decoder; `repeaterTick` asks the proxy
 * page to open `repeaterRaw` in a Repeater tab.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { record, redo as redoState, undo as undoState, type ChainState, type ChainStep, type History } from '@/utils/decoder/chain'
import { looksLikeToken } from '@/utils/decoder/detect'
import type { OperationId } from '@/utils/decoder/operations'

export type DecoderTab = 'chain' | 'token'

export const useDecoderStore = defineStore('decoder', () => {
  const input = ref<string>('')
  const steps = ref<ChainStep[]>([])
  const history = ref<History>({ past: [], future: [] })
  const tab = ref<DecoderTab>('chain')
  const tokenText = ref<string>('')
  const focusTick = ref<number>(0)
  const repeaterRaw = ref<string>('')
  const repeaterTick = ref<number>(0)

  let nextKey = 1

  function snapshot(): ChainState {
    return { input: input.value, steps: steps.value.map((step) => ({ ...step })) }
  }

  function change(apply: () => void): void {
    history.value = record(history.value, snapshot())
    apply()
  }

  function restore(state: ChainState): void {
    input.value = state.input
    steps.value = state.steps.map((step) => ({ ...step }))
  }

  /**
   * Load text from another tool and show the Decoder (the token view when
   * the text is a JWT).
   */
  function open(text: string): void {
    change(() => {
      input.value = text
      steps.value = []
    })

    tokenText.value = looksLikeToken(text) ? text : ''
    tab.value = tokenText.value ? 'token' : 'chain'
    focusTick.value += 1
  }

  /**
   * Inspect a token found in the input or in a step's output.
   */
  function inspect(text: string): void {
    tokenText.value = text
    tab.value = 'token'
  }

  function addStep(op: OperationId): void {
    change(() => {
      steps.value = [...steps.value, { key: nextKey++, op }]
    })
  }

  function removeStep(key: number): void {
    change(() => {
      steps.value = steps.value.filter((step) => step.key !== key)
    })
  }

  function moveStep(key: number, offset: -1 | 1): void {
    const index = steps.value.findIndex((step) => step.key === key)
    const target = index + offset

    if (index < 0 || target < 0 || target >= steps.value.length) {
      return
    }

    change(() => {
      const next = [...steps.value]

      ;[next[index], next[target]] = [next[target]!, next[index]!]
      steps.value = next
    })
  }

  function clear(): void {
    if (input.value || steps.value.length) {
      change(() => {
        input.value = ''
        steps.value = []
      })
    }
  }

  function undo(): void {
    const result = undoState(history.value, snapshot())

    if (result) {
      restore(result.state)
      history.value = result.history
    }
  }

  function redo(): void {
    const result = redoState(history.value, snapshot())

    if (result) {
      restore(result.state)
      history.value = result.history
    }
  }

  function focus(): void {
    focusTick.value += 1
  }

  function toRepeater(raw: string): void {
    repeaterRaw.value = raw
    repeaterTick.value += 1
  }

  return {
    input, steps, history, tab, tokenText, focusTick, repeaterRaw, repeaterTick,
    open, inspect, focus, addStep, removeStep, moveStep, clear, undo, redo, toRepeater,
  }
})
