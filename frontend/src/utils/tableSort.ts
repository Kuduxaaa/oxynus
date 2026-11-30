/**
 * Sorting of data tables: the order a click on a column header gives,
 * the `aria-sort` of a header, and sorting rows on the client with a
 * locale-aware, numeric comparison (`2` before `10`), empty values last.
 */

export type SortOrder = 'asc' | 'desc'

export interface SortState<K extends string = string> {
  key:   K | null
  order: SortOrder
}

/**
 * The state after a click on `key`: a new column starts in its
 * `initial` order, the same column reverses.
 */
export function nextSort<K extends string>(state: SortState<K>, key: K, initial: SortOrder = 'asc'): SortState<K> {
  if (state.key !== key) {
    return { key, order: initial }
  }

  return { key, order: state.order === 'asc' ? 'desc' : 'asc' }
}

export function ariaSort(state: SortState, key: string): 'ascending' | 'descending' | 'none' {
  if (state.key !== key) return 'none'

  return state.order === 'asc' ? 'ascending' : 'descending'
}

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' })

function compare(a: unknown, b: unknown): number {
  const emptyA = a === null || a === undefined || a === ''
  const emptyB = b === null || b === undefined || b === ''

  if (emptyA || emptyB) return emptyA === emptyB ? 0 : emptyA ? 1 : -1

  if (typeof a === 'number' && typeof b === 'number') return a - b

  return collator.compare(String(a), String(b))
}

/**
 * Rows sorted by `value(row)`; empty values stay last in both orders, and
 * equal rows keep their order.
 */
export function sortRows<T>(rows: readonly T[], value: (row: T) => unknown, order: SortOrder): T[] {
  return rows
    .map((row, index) => ({ row, index, value: value(row) }))
    .sort((a, b) => {
      const emptyA = a.value === null || a.value === undefined || a.value === ''
      const emptyB = b.value === null || b.value === undefined || b.value === ''

      if (emptyA !== emptyB) return emptyA ? 1 : -1

      const result = compare(a.value, b.value)

      return (order === 'asc' ? result : -result) || a.index - b.index
    })
    .map((entry) => entry.row)
}
