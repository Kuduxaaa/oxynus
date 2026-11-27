/**
 * Layout preferences of the HTTP history table: column order, widths and
 * visibility, sorting, and whether in-scope rows are highlighted.
 *
 * These are interface preferences only, kept in localStorage. Scope
 * highlighting is purely visual; what is in scope is decided and enforced
 * by the backend.
 */

import { useLocalStorage } from '@vueuse/core'
import type { ColumnOrderState, ColumnSizingState, SortingState, VisibilityState } from '@tanstack/vue-table'

export const FLOW_COLUMNS = ['star', 'id', 'method', 'host', 'path', 'tags', 'status', 'mime', 'size', 'duration', 'source', 'time'] as const

export type FlowColumn = (typeof FLOW_COLUMNS)[number]

export function useFlowTablePrefs() {
  const order = useLocalStorage<ColumnOrderState>('phantom.history.order', [...FLOW_COLUMNS])
  const sizing = useLocalStorage<ColumnSizingState>('phantom.history.sizing', {})
  const visibility = useLocalStorage<VisibilityState>('phantom.history.visibility', { source: false, time: false })
  const sorting = useLocalStorage<SortingState>('phantom.history.sorting', [{ id: 'id', desc: true }])
  const highlightScope = useLocalStorage<boolean>('phantom.history.highlightScope', false)

  order.value = withNewColumns(order.value)

  function resetLayout(): void {
    order.value = [...FLOW_COLUMNS]
    sizing.value = {}
    visibility.value = { source: false, time: false }
    sorting.value = [{ id: 'id', desc: true }]
  }

  return { order, sizing, visibility, sorting, highlightScope, resetLayout }
}

/**
 * A remembered column order with columns added since it was saved put in
 * their default place, so new columns show up for existing users.
 */
export function withNewColumns(order: string[]): string[] {
  const next = order.filter((id) => (FLOW_COLUMNS as readonly string[]).includes(id))

  FLOW_COLUMNS.forEach((id, index) => {
    if (!next.includes(id)) {
      const before = FLOW_COLUMNS[index - 1]
      const at = before ? next.indexOf(before) + 1 : 0

      next.splice(at, 0, id)
    }
  })

  return next
}
