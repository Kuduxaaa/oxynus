/**
 * Assignees of findings: the names in use (for suggestions and the
 * sidebar filter) and whether a finding matches the chosen filter.
 * Names compare without case, as the backend filter does.
 */

import type { Finding } from '@/types'

export const ALL = 'all'

export const UNASSIGNED = 'unassigned'

/**
 * The distinct names findings are assigned to, sorted, first spelling
 * kept.
 */
export function assigneeNames(items: readonly Pick<Finding, 'assignee'>[]): string[] {
  const names = new Map<string, string>()

  for (const item of items) {
    const name = item.assignee?.trim()

    if (name && !names.has(name.toLowerCase())) {
      names.set(name.toLowerCase(), name)
    }
  }

  return [...names.values()].sort((a, b) => a.localeCompare(b))
}

/**
 * Filter options: all, unassigned, then every name in use.
 */
export function assigneeOptions(items: readonly Pick<Finding, 'assignee'>[]): string[] {
  return [ALL, UNASSIGNED, ...assigneeNames(items)]
}

export function matchesAssignee(finding: Pick<Finding, 'assignee'>, key: string): boolean {
  if (key === ALL) return true
  if (key === UNASSIGNED) return !finding.assignee

  return (finding.assignee ?? '').toLowerCase() === key.toLowerCase()
}

/**
 * Finding counts per option.
 */
export function assigneeCounts(items: readonly Pick<Finding, 'assignee'>[], options: readonly string[]): Record<string, number> {
  return Object.fromEntries(options.map((key) => [key, items.filter((item) => matchesAssignee(item, key)).length]))
}
