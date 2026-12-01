/**
 * Helpers of the executive summary card.
 */

import type { ExecutiveWeek } from '@/api/executiveTypes'

export const SEVERITY_ORDER = ['critical', 'high', 'medium', 'low', 'info'] as const

/**
 * The tallest bar of the trend, at least 1 so empty weeks draw flat.
 */
export function peakOf(weeks: ExecutiveWeek[]): number {
  return Math.max(1, ...weeks.map((week) => Math.max(week.opened, week.resolved)))
}
