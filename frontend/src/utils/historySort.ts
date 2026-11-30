/**
 * Server-side sorting of the history table. The columns the backend can
 * order by (`GET /flows?sort=`) map to its sort keys; the cursor of the
 * next sorted page is the last row's id and its sort value, read the way
 * the backend compares it (missing status, size and duration are 0).
 * Other columns sort the loaded rows only. Pure functions.
 */

import type { SortingState } from '@tanstack/vue-table'
import type { FlowQuery, FlowSortKey } from '@/api/queries'
import type { ProxyEntry } from '@/types'

const SERVER_KEYS: Record<string, FlowSortKey> = {
  id:       'id',
  time:     'id',
  method:   'method',
  host:     'host',
  status:   'status',
  size:     'size',
  duration: 'duration',
}

/**
 * The sort part of a history query for the table's sorting, or nothing
 * for the default (newest first) and for columns only the loaded rows
 * can sort by.
 */
export function sortQuery(sorting: SortingState): Pick<FlowQuery, 'sort' | 'order'> {
  const first = sorting[0]
  const key = first ? SERVER_KEYS[first.id] : undefined

  if (!first || !key || (key === 'id' && first.desc)) {
    return {}
  }

  return { sort: key, order: first.desc ? 'desc' : 'asc' }
}

/**
 * The cursor parameters of the page after `last` under `query`.
 */
export function nextPage(query: FlowQuery, last: ProxyEntry): Pick<FlowQuery, 'before_id' | 'sort_value'> {
  switch (query.sort) {
    case 'method':   return { before_id: last.id, sort_value: last.method }
    case 'host':     return { before_id: last.id, sort_value: last.host }
    case 'status':   return { before_id: last.id, sort_value: String(last.status || 0) }
    case 'size':     return { before_id: last.id, sort_value: String(last.size || 0) }
    case 'duration': return { before_id: last.id, sort_value: String(last.dur || 0) }
    default:         return { before_id: last.id }
  }
}
