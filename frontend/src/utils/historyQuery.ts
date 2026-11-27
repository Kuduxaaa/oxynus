/**
 * The history filter bar as data: how it becomes a server query
 * (`GET /flows`), a saved view query, and the test a live flow must pass
 * to join an already filtered list. Pure functions, no DOM or stores.
 *
 * Every filter runs on the server. "Failed requests" is the exception:
 * failures have no status code, so when it is chosen the status filter
 * runs on the loaded rows instead.
 */

import type { HistoryViewQuery } from '@/api/annotationTypes'
import type { FlowQuery } from '@/api/resources'
import type { FlowKind } from '@/api/websocketTypes'
import type { ProxyEntry } from '@/types'

export type StatusClass = '2' | '3' | '4' | '5' | 'error'

export type HistoryScope = 'all' | 'in-scope' | 'bookmarked' | `view:${number}`

export interface HistoryFilters {
  search:   string
  methods:  Set<string>
  statuses: Set<StatusClass>
  host:     string | null
  scope:    HistoryScope
  tagIds:   Set<number>
  kinds?:   Set<FlowKind>
}

/**
 * The saved view id of a scope, or null.
 */
export function viewIdOf(scope: HistoryScope): number | null {
  return scope.startsWith('view:') ? Number(scope.slice(5)) : null
}

/**
 * Whether the status filter has to run on loaded rows.
 */
export function statusFilterIsLocal(statuses: Set<StatusClass>): boolean {
  return statuses.has('error')
}

/**
 * Query parameters of `GET /flows` for the filters (without paging).
 */
export function toFlowQuery(filters: HistoryFilters): FlowQuery {
  const query: FlowQuery = {}
  const viewId = viewIdOf(filters.scope)
  const search = filters.search.trim()

  if (filters.scope === 'in-scope') query.in_scope = true
  if (filters.scope === 'bookmarked') query.bookmarked = true
  if (viewId !== null) query.view_id = viewId
  if (filters.host) query.host = [filters.host]
  if (filters.methods.size) query.method = [...filters.methods].sort()
  if (search) query.search = search
  if (filters.tagIds.size) query.tag = [...filters.tagIds].sort((a, b) => a - b)
  if (filters.kinds?.size === 1) query.kind = [...filters.kinds][0]

  if (filters.statuses.size && !statusFilterIsLocal(filters.statuses)) {
    query.status_class = [...filters.statuses].map(Number).sort()
  }

  return query
}

/**
 * Whether a query filters anything; an empty one shows the live history.
 */
export function isFiltered(query: FlowQuery): boolean {
  return Object.keys(query).some((key) => key !== 'limit' && key !== 'before_id')
}

/**
 * A stable key of a query, to skip reloading when nothing changed.
 */
export function queryKey(query: FlowQuery): string {
  return JSON.stringify(Object.keys(query).sort().map((key) => [key, query[key as keyof FlowQuery]]))
}

/**
 * Whether one row passes a status filter (local evaluation).
 */
export function statusMatches(row: ProxyEntry, statuses: Set<StatusClass>): boolean {
  if (!statuses.size) {
    return true
  }

  return statuses.has(row.error ? 'error' : (String(row.status)[0] as StatusClass))
}

/**
 * Whether a row passes a saved view query, as the backend evaluates it.
 */
export function matchesView(row: ProxyEntry, view: HistoryViewQuery): boolean {
  const search = view.search?.trim().toLowerCase()

  if (view.in_scope !== undefined && view.in_scope !== null && row.in_scope !== view.in_scope) return false
  if (view.bookmarked !== undefined && view.bookmarked !== null && row.bookmarked !== view.bookmarked) return false
  if (view.hosts?.length && !view.hosts.includes(row.host.toLowerCase())) return false
  if (view.methods?.length && !view.methods.includes(row.method.toUpperCase())) return false
  if (view.status_classes?.length && !view.status_classes.includes(Math.floor(row.status / 100))) return false
  if (view.tag_ids?.length && !view.tag_ids.some((id) => row.tag_ids.includes(id))) return false

  return !search || `${row.host}`.toLowerCase().includes(search) || row.path.toLowerCase().includes(search)
}

/**
 * Whether a newly captured row belongs in a list filtered by `filters`
 * (and by `view`, when a saved view is open).
 */
export function matchesFilters(row: ProxyEntry, filters: HistoryFilters, view: HistoryViewQuery | null): boolean {
  if (view && !matchesView(row, view)) {
    return false
  }

  if (filters.kinds?.size === 1 && !filters.kinds.has(row.kind)) {
    return false
  }

  return matchesView(row, {
    v:              1,
    in_scope:       filters.scope === 'in-scope' ? true : null,
    bookmarked:     filters.scope === 'bookmarked' ? true : null,
    hosts:          filters.host ? [filters.host.toLowerCase()] : [],
    methods:        [...filters.methods],
    status_classes: [],
    search:         filters.search,
    tag_ids:        [...filters.tagIds],
  }) && statusMatches(row, filters.statuses)
}

/**
 * The saved view query of the current filters, on top of an open view
 * (current filters narrow it, so they win where both are set).
 */
export function toViewQuery(filters: HistoryFilters, base: HistoryViewQuery | null): HistoryViewQuery {
  const numeric = [...filters.statuses].filter((status) => status !== 'error').map(Number)

  return {
    v:              1,
    methods:        filters.methods.size ? [...filters.methods].sort() : base?.methods ?? [],
    status_classes: numeric.length ? numeric.sort() : base?.status_classes ?? [],
    hosts:          filters.host ? [filters.host] : base?.hosts ?? [],
    in_scope:       filters.scope === 'in-scope' ? true : base?.in_scope ?? null,
    search:         filters.search.trim() || base?.search || null,
    tag_ids:        filters.tagIds.size ? [...filters.tagIds].sort((a, b) => a - b) : base?.tag_ids ?? [],
    bookmarked:     filters.scope === 'bookmarked' ? true : base?.bookmarked ?? null,
  }
}

/**
 * How many filters a view query sets, for its subtitle.
 */
export function viewFilterCount(query: HistoryViewQuery): number {
  return [
    query.methods?.length,
    query.status_classes?.length,
    query.hosts?.length,
    query.tag_ids?.length,
    query.search ? 1 : 0,
    query.in_scope !== null && query.in_scope !== undefined ? 1 : 0,
    query.bookmarked ? 1 : 0,
  ].filter(Boolean).length
}
