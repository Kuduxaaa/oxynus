/**
 * TanStack table instance of the HTTP history, bound to the remembered
 * layout preferences, plus the grid template its rows share.
 */

import { computed } from 'vue'
import {
  getCoreRowModel,
  getSortedRowModel,
  useVueTable,
  type ColumnDef,
  type Updater,
} from '@tanstack/vue-table'
import { useFlowTablePrefs, type FlowColumn } from '@/composables/useFlowTablePrefs'
import type { ProxyEntry } from '@/types'
import { COLUMN_META, FLOW_ACCESSORS } from '@/utils/flowColumns'

const columns: ColumnDef<ProxyEntry>[] = (Object.keys(COLUMN_META) as FlowColumn[]).map((id) => ({
  id,
  accessorFn: FLOW_ACCESSORS[id],
  header:     COLUMN_META[id].label,
  size:       COLUMN_META[id].size,
  minSize:    COLUMN_META[id].min,
  maxSize:    id === 'star' ? COLUMN_META[id].size : 900,
  enableResizing: id !== 'star',
}))

function apply<T>(updater: Updater<T>, current: T): T {
  return typeof updater === 'function' ? (updater as (old: T) => T)(current) : updater
}

/**
 * Create the table for the given rows.
 *
 * Args:
 *     data: Getter of the rows to show, already filtered.
 *
 * Returns:
 *     The table, its sorted rows, the visible columns, the shared CSS grid
 *     template, the minimum width in pixels and the layout preferences.
 */
export function useFlowTable(data: () => ProxyEntry[]) {
  const prefs = useFlowTablePrefs()

  const table = useVueTable({
    get data() {
      return data()
    },
    columns,
    columnResizeMode:  'onChange',
    enableSortingRemoval: false,
    getRowId:          (row) => String(row.id),
    getCoreRowModel:   getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    state: {
      get sorting() {
        return prefs.sorting.value
      },
      get columnOrder() {
        return prefs.order.value
      },
      get columnSizing() {
        return prefs.sizing.value
      },
      get columnVisibility() {
        return prefs.visibility.value
      },
    },
    onSortingChange:          (updater) => (prefs.sorting.value = apply(updater, prefs.sorting.value)),
    onColumnOrderChange:      (updater) => (prefs.order.value = apply(updater, prefs.order.value)),
    onColumnSizingChange:     (updater) => (prefs.sizing.value = apply(updater, prefs.sizing.value)),
    onColumnVisibilityChange: (updater) => (prefs.visibility.value = apply(updater, prefs.visibility.value)),
  })

  const rows = computed(() => table.getRowModel().rows)

  const visibleColumns = computed(() => table.getVisibleLeafColumns())

  const gridTemplate = computed<string>(() =>
    visibleColumns.value
      .map((column) => (column.id === 'path' ? `minmax(${column.getSize()}px, 1fr)` : `${column.getSize()}px`))
      .join(' '),
  )

  const minWidth = computed<number>(() => visibleColumns.value.reduce((sum, column) => sum + column.getSize(), 0) + 16)

  return { table, rows, visibleColumns, gridTemplate, minWidth, prefs }
}
