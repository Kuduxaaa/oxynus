/**
 * Words for bounty states and scope changes, kept apart so nothing reads
 * as permission it is not: submissions, visibility and bounty
 * eligibility each say what the provider said, and "unknown" stays
 * unknown. Pure functions.
 */

import type { AccountStatus, BountyProgram, ProgramFlag, ScopeChange, ScopeItem } from '@/api/bountyTypes'

export const SUBMISSIONS: Record<BountyProgram['submissions'], string> = {
  open:    'Open',
  paused:  'Paused',
  closed:  'Closed',
  unknown: 'Unknown',
}

export const VISIBILITY: Record<BountyProgram['visibility'], string> = {
  public:  'Public',
  private: 'Private',
  invited: 'Invited',
  unknown: 'Unknown',
}

export const ACCOUNT_STATUS: Record<AccountStatus, string> = {
  connected:   'Connected',
  auth_failed: 'Token refused',
  forbidden:   'Access denied',
  unavailable: 'Unreachable',
  unknown:     'Not checked',
  token_expired: 'Token expired',
  token_revoked: 'Token revoked',
  api_disabled:  'API disabled for the account',
  unverified:    'Identity not verified',
  no_scope:      'Token lacks a scope',
}

/**
 * What each platform asks for when connecting, and where the researcher
 * finds it.
 */
export const PROVIDERS = {
  hackerone: {
    label:    'HackerOne',
    username: 'API username',
    token:    'API token',
    help:     'An API token from your HackerOne settings (API Token). Phantom checks it, keeps it encrypted on this machine and only reads: programs, their rules and scopes, and your reports.',
  },
  bugcrowd: {
    label:    'Bugcrowd',
    username: 'Token username',
    token:    'Token password',
    help:     'A Hacker API token from bugcrowd.com/settings/api_credentials with read:engagement_list and read:submissions only (no write scope). Your identity must be verified. Phantom checks it, keeps it encrypted and only reads.',
  },
} as const

export const PROVIDER_LABEL: Record<string, string> = { hackerone: 'HackerOne', bugcrowd: 'Bugcrowd', manual: 'Private engagement' }

export function bountyLabel(value: boolean | null): string {
  return value === null ? 'Bounty unknown' : value ? 'Bounty' : 'No bounty'
}

/**
 * One line for a scope item: in or out of scope, then bounty eligibility.
 */
export function itemLine(item: ScopeItem): string {
  const scope = item.in_scope ? 'In scope' : 'Out of scope'
  const bounty = item.bounty === null ? 'bounty not stated' : item.bounty ? 'eligible for bounty' : 'not eligible for bounty'

  return `${scope} · ${bounty}${item.max_severity ? ` · up to ${item.max_severity}` : ''}`
}

const FIELD_WORDS: Record<string, string> = {
  in_scope:     'scope',
  bounty:       'bounty',
  instruction:  'instructions',
  max_severity: 'max severity',
  identifier:   'asset',
  asset_type:   'type',
}

/**
 * What changed in one item, in words: `scope: out → in`.
 */
export function changeLine(change: ScopeChange): string {
  return Object.entries(change.fields)
    .map(([field, [before, after]]) => `${FIELD_WORDS[field] ?? field}: ${shown(field, before)} → ${shown(field, after)}`)
    .join(' · ')
}

function shown(field: string, value: unknown): string {
  if (field === 'in_scope') return value ? 'in' : 'out'
  if (field === 'bounty') return value === null || value === undefined ? 'unknown' : value ? 'eligible' : 'not eligible'
  if (value === null || value === undefined || value === '') return '—'

  return String(value).slice(0, 60)
}

export const FLAGS: { id: ProgramFlag; label: string; short: string; hint: string }[] = [
  { id: 'safe_harbor', label: 'Safe harbor', short: 'SH', hint: 'Gold standard safe harbor' },
  { id: 'fast_payments', label: 'Fast payments', short: 'FP', hint: 'Pays bounties quickly' },
  { id: 'open_scope', label: 'Open scope', short: 'OS', hint: 'Reports on assets outside the listed scope are considered' },
  { id: 'triage_active', label: 'Managed triage', short: 'TR', hint: 'Triage by the platform is active' },
]

/**
 * A bounty amount in the program's currency, or a dash when unknown.
 */
export function money(value: number | null, currency: string | null): string {
  if (value === null) return '—'

  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency: (currency || 'usd').toUpperCase(), maximumFractionDigits: 0 }).format(value)
  } catch {
    return `${Math.round(value)} ${currency ?? ''}`.trim()
  }
}

/**
 * The year a program started accepting reports, or a dash.
 */
export function startedLabel(value: string | null): string {
  return value ? String(new Date(value).getFullYear()) : '—'
}
