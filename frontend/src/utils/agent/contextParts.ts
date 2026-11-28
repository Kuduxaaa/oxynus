/**
 * Light summaries of what modules show, for the workspace context: the
 * method, host, path and status of a request, a finding's title,
 * severity and status, a note's title. Text is masked exactly as the
 * screen masks it; bodies and full texts are never included.
 */

import type { BridgeRef, ContextScalar, VisibleItem } from '@/api/bridgeTypes'
import type { HistoryFilters } from '@/utils/historyQuery'
import type { ProxyEntry } from '@/types'
import { maskText, maskUrl } from '@/utils/secrets'

/**
 * A history row as a visible item.
 */
export function flowItem(entry: ProxyEntry): VisibleItem {
  return {
    kind:    'flow',
    id:      entry.id,
    summary: { method: entry.method, host: entry.host, path: maskUrl(entry.path).slice(0, 200), status: entry.status, kind: entry.kind },
  }
}

/**
 * The history filters as context filters (only those set).
 */
export function historyFilters(filters: HistoryFilters): Record<string, ContextScalar | ContextScalar[]> {
  const result: Record<string, ContextScalar | ContextScalar[]> = {}

  if (filters.host) result.host = filters.host
  if (filters.search.trim()) result.search = maskText(filters.search.trim())
  if (filters.methods.size) result.method = [...filters.methods]
  if (filters.statuses.size) result.status = [...filters.statuses]
  if (filters.tagIds.size) result.tag = [...filters.tagIds]
  if (filters.kinds?.size) result.type = [...filters.kinds]
  if (filters.scope !== 'all') result.scope = filters.scope

  return result
}

/**
 * A titled object (finding, note, report) as a visible item.
 */
export function titledItem(kind: BridgeRef['kind'], id: number, title: string, extra: Record<string, ContextScalar> = {}): VisibleItem {
  return { kind, id, summary: { title: maskText(title).slice(0, 200), ...extra } }
}

/**
 * The headings of a Markdown text, as a short outline ("Summary /
 * Steps / Impact"), masked.
 */
export function outline(body: string, limit = 200): string {
  const headings = [...body.matchAll(/^#{1,3}\s+(.+)$/gm)].map((match) => match[1]!.trim())

  return maskText(headings.join(' / ')).slice(0, limit)
}
