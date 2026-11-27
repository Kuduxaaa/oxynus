/**
 * Comparer options: the defaults a new working comparison starts from,
 * the labels of a comparison and its sides, and the saved list order.
 */

import type { Comparison, ComparisonFlow, ComparisonOptions, ComparerView } from '@/api/comparerTypes'
import { DEFAULT_IGNORED } from '@/utils/comparer'
import { maskUrl } from '@/utils/secrets'

export const VIEWS: { id: ComparerView; label: string }[] = [
  { id: 'split',   label: 'Split' },
  { id: 'unified', label: 'Unified' },
  { id: 'bytes',   label: 'Bytes' },
]

export const DEFAULT_OPTIONS: ComparisonOptions = {
  part:              'response',
  view:              'split',
  body_only:         false,
  pretty:            true,
  ignore_whitespace: false,
  collapse:          true,
  ignored_headers:   [...DEFAULT_IGNORED],
}

/**
 * Options with every field present: stored or remembered values over
 * the defaults, unknown views falling back to Split.
 */
export function withDefaults(options: Partial<ComparisonOptions> | null | undefined): ComparisonOptions {
  const merged = { ...DEFAULT_OPTIONS, ...(options ?? {}) }

  return {
    ...merged,
    view:            VIEWS.some((item) => item.id === merged.view) ? merged.view : 'split',
    ignored_headers: [...(merged.ignored_headers ?? DEFAULT_IGNORED)],
  }
}

/**
 * The name shown for a comparison.
 */
export function comparisonTitle(comparison: Comparison | null): string {
  if (!comparison || !comparison.saved) {
    return 'Working comparison'
  }

  return comparison.title || `Comparison ${comparison.id}`
}

/**
 * A side as `METHOD host/path`, secrets masked.
 */
export function sideLabel(side: ComparisonFlow | null): string {
  return side ? `${side.method} ${maskUrl(`${side.host}${side.path}`)}` : 'empty'
}

/**
 * Pinned first, then newest change first, then newest id.
 */
export function bySavedOrder(a: Comparison, b: Comparison): number {
  if (a.pinned !== b.pinned) {
    return a.pinned ? -1 : 1
  }

  const changed = (item: Comparison): string => item.updated_at ?? item.created_at ?? ''

  return changed(b).localeCompare(changed(a)) || b.id - a.id
}
