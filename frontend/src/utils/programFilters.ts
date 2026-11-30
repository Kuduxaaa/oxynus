/**
 * Filters of the program directory as one value: the quick view chosen
 * in the sidebar plus the chips above the table. Pure functions turn
 * them into a directory query and describe them in words.
 */

import type { DirectoryQuery, ProgramFlag } from '@/api/bountyTypes'

export type ProgramView = 'all' | 'watched' | 'vaults' | 'reported'

export interface ProgramFilters {
  view:        ProgramView
  search:      string
  submissions: 'any' | 'open' | 'paused' | 'closed'
  rewards:     'any' | 'bounty' | 'vdp'
  visibility:  'any' | 'public' | 'private'
  assetType:   string
  scope:       'any' | 'changed7' | 'changed30' | 'review'
  flags:       ProgramFlag[]
}

export const EMPTY_FILTERS: ProgramFilters = { view: 'all', search: '', submissions: 'any', rewards: 'any', visibility: 'any', assetType: 'any', scope: 'any', flags: [] }

export const VIEWS: { id: ProgramView; label: string; icon: 'list' | 'star' | 'vault' | 'report' }[] = [
  { id: 'all', label: 'All programs', icon: 'list' },
  { id: 'watched', label: 'Watched', icon: 'star' },
  { id: 'vaults', label: 'With a vault', icon: 'vault' },
  { id: 'reported', label: 'Reported to', icon: 'report' },
]

export const CHOICES = {
  submissions: [['any', 'Any'], ['open', 'Open'], ['paused', 'Paused'], ['closed', 'Closed']],
  rewards:     [['any', 'Any'], ['bounty', 'Bounty'], ['vdp', 'No bounty (VDP)']],
  visibility:  [['any', 'Any'], ['public', 'Public'], ['private', 'Private']],
  assetType:   [
    ['any', 'Any'], ['URL', 'URL'], ['WILDCARD', 'Wildcard domain'], ['CIDR', 'CIDR range'], ['IP_ADDRESS', 'IP address'],
    ['GOOGLE_PLAY_APP_ID', 'Android app'], ['APPLE_STORE_APP_ID', 'iOS app'], ['SOURCE_CODE', 'Source code'],
    ['DOWNLOADABLE_EXECUTABLES', 'Executable'], ['HARDWARE', 'Hardware'], ['SMART_CONTRACT', 'Smart contract'], ['OTHER', 'Other'],
  ],
  scope:       [['any', 'Any'], ['changed7', 'Changed this week'], ['changed30', 'Changed this month'], ['review', 'Awaiting review']],
} as const

const CHANGED_DAYS: Record<ProgramFilters['scope'], number | undefined> = { any: undefined, changed7: 7, changed30: 30, review: undefined }

/**
 * The directory query of a set of filters (without sort and paging).
 */
export function toQuery(filters: ProgramFilters): DirectoryQuery {
  return {
    search:      filters.search.trim() || undefined,
    submissions: filters.submissions === 'any' ? undefined : filters.submissions,
    bounties:    filters.rewards === 'any' ? undefined : filters.rewards === 'bounty',
    visibility:  filters.visibility === 'any' ? undefined : filters.visibility,
    watched:     filters.view === 'watched' ? true : undefined,
    vault:       filters.view === 'vaults' ? true : undefined,
    reported:    filters.view === 'reported' ? true : undefined,
    flags:       filters.flags.length ? [...filters.flags] : undefined,
    asset_type:  filters.assetType === 'any' ? undefined : filters.assetType,
    changed_days: CHANGED_DAYS[filters.scope],
    review:      filters.scope === 'review' ? true : undefined,
  }
}

/**
 * The filters a saved directory query stands for (the inverse of
 * `toQuery`); values the bar has no chip for are dropped.
 */
export function fromQuery(query: DirectoryQuery): ProgramFilters {
  const view: ProgramView = query.watched ? 'watched' : query.vault ? 'vaults' : query.reported ? 'reported' : 'all'
  const scope: ProgramFilters['scope'] = query.review ? 'review' : query.changed_days && query.changed_days <= 7 ? 'changed7' : query.changed_days ? 'changed30' : 'any'

  return {
    view,
    search:      query.search ?? '',
    submissions: (['open', 'paused', 'closed'] as const).find((value) => value === query.submissions) ?? 'any',
    rewards:     query.bounties === undefined || query.bounties === null ? 'any' : query.bounties ? 'bounty' : 'vdp',
    visibility:  (['public', 'private'] as const).find((value) => value === query.visibility) ?? 'any',
    assetType:   query.asset_type ?? 'any',
    scope,
    flags:       [...(query.flags ?? [])],
  }
}

/**
 * How many chip filters are set (the view and search are not counted).
 */
export function activeCount(filters: ProgramFilters): number {
  return Number(filters.submissions !== 'any') + Number(filters.rewards !== 'any') + Number(filters.visibility !== 'any')
    + Number(filters.assetType !== 'any') + Number(filters.scope !== 'any') + filters.flags.length
}

/**
 * The label of a chosen value, for a chip.
 */
export function choiceLabel(kind: keyof typeof CHOICES, value: string): string {
  return CHOICES[kind].find(([id]) => id === value)?.[1] ?? value
}
