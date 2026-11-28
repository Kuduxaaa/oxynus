/**
 * Token expiry: the presets offered when creating a token, turning a
 * choice into the ISO time the backend stores, and describing times
 * relative to now in both directions.
 */

export type ExpiryChoice = '7' | '30' | '90' | 'custom' | 'never'

export const EXPIRY_OPTIONS: { value: ExpiryChoice; label: string }[] = [
  { value: '7',      label: '7 days' },
  { value: '30',     label: '30 days' },
  { value: '90',     label: '90 days' },
  { value: 'custom', label: 'Custom' },
  { value: 'never',  label: 'Never' },
]

const DAY = 86_400_000

/**
 * The expiry for a choice, as an ISO time, or null for "never".
 *
 * A custom date (`YYYY-MM-DD`) expires at the end of that local day; an
 * empty or invalid custom date yields `undefined` (not chosen yet).
 */
export function expiryFor(choice: ExpiryChoice, custom: string, now: Date = new Date()): string | null | undefined {
  if (choice === 'never') {
    return null
  }

  if (choice !== 'custom') {
    return new Date(now.getTime() + Number(choice) * DAY).toISOString()
  }

  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(custom)

  if (!match) {
    return undefined
  }

  const end = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]), 23, 59, 59)

  return Number.isNaN(end.getTime()) || end.getTime() <= now.getTime() ? undefined : end.toISOString()
}

/**
 * A time relative to now: "in 3d", "5m ago", "just now".
 */
export function relative(value: string | null, now: Date = new Date()): string {
  if (!value) {
    return '—'
  }

  const delta = new Date(value).getTime() - now.getTime()
  const minutes = Math.round(Math.abs(delta) / 60_000)

  if (minutes < 1) {
    return 'just now'
  }

  const [amount, unit] = minutes < 60 ? [minutes, 'm'] : minutes < 1440 ? [Math.round(minutes / 60), 'h'] : [Math.round(minutes / 1440), 'd']

  return delta > 0 ? `in ${amount}${unit}` : `${amount}${unit} ago`
}

/**
 * How a token's expiry reads in lists.
 */
export function describeExpiry(expiresAt: string | null, now: Date = new Date()): string {
  if (!expiresAt) {
    return 'Never expires'
  }

  return new Date(expiresAt).getTime() <= now.getTime() ? `Expired ${relative(expiresAt, now)}` : `Expires ${relative(expiresAt, now)}`
}
