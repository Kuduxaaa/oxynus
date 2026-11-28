/**
 * Token expiry: the presets offered when creating a token, turning a
 * choice into the ISO time the backend stores, and describing times
 * relative to now in both directions.
 */

import { t, tn } from '@/i18n'
import { timeFromNow } from '@/i18n/format'

export type ExpiryChoice = '7' | '30' | '90' | 'custom' | 'never'

/**
 * One expiry choice whose label is translated whenever read.
 */
function option(value: ExpiryChoice, label: () => string): { value: ExpiryChoice; label: string } {
  return {
    value,

    get label(): string {
      return label()
    },
  }
}

export const EXPIRY_OPTIONS: { value: ExpiryChoice; label: string }[] = [
  option('7',      () => tn('connections.expiry.days', 7)),
  option('30',     () => tn('connections.expiry.days', 30)),
  option('90',     () => tn('connections.expiry.days', 90)),
  option('custom', () => t('connections.expiry.custom')),
  option('never',  () => t('connections.expiry.never')),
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

  return timeFromNow(new Date(value), now.getTime())
}

/**
 * How a token's expiry reads in lists.
 */
export function describeExpiry(expiresAt: string | null, now: Date = new Date()): string {
  if (!expiresAt) {
    return t('connections.expiry.neverExpires')
  }

  const when = relative(expiresAt, now)

  return new Date(expiresAt).getTime() <= now.getTime() ? t('connections.expiry.expired', { when }) : t('connections.expiry.expires', { when })
}
