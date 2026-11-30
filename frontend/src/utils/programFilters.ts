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
  flags:       ProgramFlag[]
}

export const EMPTY_FILTERS: ProgramFilters = { view: 'all', search: '', submissions: 'any', rewards: 'any', visibility: 'any', flags: [] }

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
} as const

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
  }
}

/**
 * How many chip filters are set (the view and search are not counted).
 */
export function activeCount(filters: ProgramFilters): number {
  return Number(filters.submissions !== 'any') + Number(filters.rewards !== 'any') + Number(filters.visibility !== 'any') + filters.flags.length
}

/**
 * The label of a chosen value, for a chip.
 */
export function choiceLabel(kind: keyof typeof CHOICES, value: string): string {
  return CHOICES[kind].find(([id]) => id === value)?.[1] ?? value
}
