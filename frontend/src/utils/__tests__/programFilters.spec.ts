import { describe, expect, it } from 'vitest'
import { EMPTY_FILTERS, activeCount, choiceLabel, toQuery } from '../programFilters'

describe('program filters', () => {
  it('leave everything out of the query when nothing is set', () => {
    expect(Object.values(toQuery(EMPTY_FILTERS)).filter((value) => value !== undefined)).toEqual([])
  })

  it('map the view, chips and badges onto the directory query', () => {
    const filters = { ...EMPTY_FILTERS, view: 'vaults' as const, search: '  acme ', rewards: 'vdp' as const, flags: ['safe_harbor' as const] }

    expect(toQuery(filters)).toMatchObject({ search: 'acme', vault: true, bounties: false, flags: ['safe_harbor'] })
    expect(activeCount(filters)).toBe(2)
    expect(choiceLabel('rewards', 'vdp')).toBe('No bounty (VDP)')
  })
})
