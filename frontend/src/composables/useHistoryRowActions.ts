/**
 * Row actions of the proxy history that hand a request to another tool:
 * the repeater (load the full exchange first) and the comparer (fill the
 * next slot, and report when both slots are full).
 */

import { useFlowActions } from '@/composables/useFlowActions'
import { useComparerStore } from '@/stores/comparer'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'

export interface HistoryRowHandlers {
  repeat:   (send: boolean) => void
  compared: (full: boolean) => void
}

export function useHistoryRowActions(on: HistoryRowHandlers) {
  const proxy = useProxyStore()
  const ui = useUiStore()
  const actions = useFlowActions()
  const comparer = useComparerStore()

  /**
   * Load the row's full exchange, then hand it to the repeater.
   */
  async function repeat(row: ProxyEntry, send: boolean): Promise<void> {
    try {
      await proxy.select(row.id)
      on.repeat(send)
    } catch (error) {
      ui.fail(error)
    }
  }

  /**
   * Put the row into the next comparer slot; once both slots are filled,
   * switch to the comparer.
   */
  async function compare(row: ProxyEntry): Promise<void> {
    try {
      const side = await comparer.place(await actions.load(row))

      ui.notify(side === 'left' ? 'Added as A — pick a second request to compare' : 'Added as B')
      on.compared(side === 'right')
    } catch (error) {
      ui.fail(error)
    }
  }

  return { repeat, compare }
}
