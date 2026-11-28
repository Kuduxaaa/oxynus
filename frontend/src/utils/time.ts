/**
 * Time-related helpers for relative-date formatting and date construction.
 * Wording and numbers follow the interface language (`i18n/format.ts`).
 */

import { timeAgo } from '@/i18n/format'

/**
 * Build a Date `mins` minutes in the past relative to now.
 */
export function ago(mins: number): Date {
  return new Date(Date.now() - mins * 60_000)
}

/**
 * Format a Date as a short, human-friendly relative string ("8m ago", "2d ago", "May 14").
 */
export function fmtRel(d: Date): string {
  return timeAgo(d)
}
