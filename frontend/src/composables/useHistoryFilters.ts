/**
 * Filters of the HTTP history pane.
 *
 * Search, method and status are local to the pane; the scope view and
 * the host filter come from the proxy sidebar and are passed in as
 * getters. Filters apply to the history already loaded in the store.
 */

import { computed, ref } from 'vue'
import { useProxyStore } from '@/stores/proxy'
import type { HttpMethod, ProxyEntry } from '@/types'

export type StatusClass = '2' | '3' | '4' | '5' | 'error'

export interface HistoryFilterOptions {
  host:        () => string | null
  inScopeOnly: () => boolean
  clearHost:   () => void
}

export const HISTORY_METHODS: HttpMethod[] = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD']

export const HISTORY_STATUSES: { id: StatusClass; label: string }[] = [
  { id: '2',     label: '2xx Success' },
  { id: '3',     label: '3xx Redirect' },
  { id: '4',     label: '4xx Client error' },
  { id: '5',     label: '5xx Server error' },
  { id: 'error', label: 'Failed requests' },
]

/**
 * A copy of `set` with `value` added, or removed if it was there.
 */
export function toggled<T>(set: Set<T>, value: T): Set<T> {
  const next = new Set(set)

  if (next.has(value)) {
    next.delete(value)
  } else {
    next.add(value)
  }

  return next
}

/**
 * Create the filter state of one history pane.
 *
 * Args:
 *     options: Getters for the sidebar's host and scope filters, and how
 *         to clear the host filter.
 *
 * Returns:
 *     The search text, method and status sets, the filtered rows, the
 *     number of active filters and a function that clears them all.
 */
export function useHistoryFilters(options: HistoryFilterOptions) {
  const proxy = useProxyStore()

  const search = ref<string>('')
  const methods = ref<Set<string>>(new Set())
  const statuses = ref<Set<StatusClass>>(new Set())

  const filtered = computed<ProxyEntry[]>(() => {
    const needle = search.value.trim().toLowerCase()
    const host = options.host()
    const inScopeOnly = options.inScopeOnly()

    return proxy.items.filter((row) => {
      if (inScopeOnly && !row.in_scope) return false
      if (host && row.host !== host) return false
      if (methods.value.size && !methods.value.has(row.method)) return false

      if (statuses.value.size) {
        const status: StatusClass = row.error ? 'error' : (String(row.status)[0] as StatusClass)

        if (!statuses.value.has(status)) return false
      }

      return !needle || `${row.host}${row.path} ${row.status} ${row.mime}`.toLowerCase().includes(needle)
    })
  })

  const activeFilters = computed<number>(() => methods.value.size + statuses.value.size + (options.host() ? 1 : 0) + (search.value ? 1 : 0))

  function clearFilters(): void {
    search.value = ''
    methods.value = new Set()
    statuses.value = new Set()
    options.clearHost()
  }

  return { search, methods, statuses, filtered, activeFilters, clearFilters }
}
