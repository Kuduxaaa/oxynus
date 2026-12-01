/**
 * Dates for remediation and risk acceptance, as the backend expects them
 * (`YYYY-MM-DD`, local calendar day): an acceptance ends after today and
 * at most 365 days from now.
 */

export const MAX_ACCEPTANCE_DAYS = 365

/**
 * The calendar day `days` from today.
 */
export function isoDay(days: number, from: Date = new Date()): string {
  const day = new Date(from.getFullYear(), from.getMonth(), from.getDate() + days)

  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

/**
 * The last day an acceptance may run to.
 */
export function acceptanceLimit(from: Date = new Date()): string {
  return isoDay(MAX_ACCEPTANCE_DAYS, from)
}
