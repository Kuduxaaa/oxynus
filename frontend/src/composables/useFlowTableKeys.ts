/**
 * Keyboard of the HTTP history table: arrow keys walk the sorted rows
 * (Shift extends the selection), R opens the selected row in the
 * repeater and Shift+R replays it at once.
 */

import type { ProxyEntry } from '@/types'
import type { SelectMode } from '@/utils/rowSelection'

export interface FlowTableKeyOptions {
  ordered:  () => ProxyEntry[]
  selected: () => number | null
  select:   (entry: ProxyEntry, mode: SelectMode, ordered: number[]) => void
  repeat:   (entry: ProxyEntry, send: boolean) => void
}

export function useFlowTableKeys(options: FlowTableKeyOptions) {
  function onKeydown(event: KeyboardEvent): void {
    const rows = options.ordered()
    const index = rows.findIndex((row) => row.id === options.selected())

    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()

      const next = rows[Math.min(rows.length - 1, Math.max(0, index + (event.key === 'ArrowDown' ? 1 : -1)))]

      if (next) {
        options.select(next, event.shiftKey ? 'range' : 'single', rows.map((row) => row.id))
      }

      return
    }

    const current = rows[index]

    if (current && event.key.toLowerCase() === 'r' && !event.ctrlKey && !event.metaKey) {
      event.preventDefault()
      options.repeat(current, event.shiftKey)
    }
  }

  return { onKeydown }
}
