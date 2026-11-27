/**
 * Comparer slots: two captured exchanges picked from history to diff.
 *
 * Only the flow ids and their loaded details live here, for the current
 * session; the exchanges themselves stay in the backend's history.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { FlowDetail } from '@/api/types'

export type ComparerSide = 'left' | 'right'

export const useComparerStore = defineStore('comparer', () => {
  const left = ref<FlowDetail | null>(null)
  const right = ref<FlowDetail | null>(null)

  /**
   * Put a flow into a slot. Without a side it fills the left slot first,
   * then the right one, so two clicks make a comparison.
   */
  function place(flow: FlowDetail, side?: ComparerSide): ComparerSide {
    const target: ComparerSide = side ?? (left.value === null || right.value !== null ? 'left' : 'right')

    if (target === 'left') {
      left.value = flow

      if (!side) {
        right.value = null
      }
    } else {
      right.value = flow
    }

    return target
  }

  function swap(): void {
    ;[left.value, right.value] = [right.value, left.value]
  }

  function clear(side?: ComparerSide): void {
    if (!side || side === 'left') left.value = null
    if (!side || side === 'right') right.value = null
  }

  return { left, right, place, swap, clear }
})
