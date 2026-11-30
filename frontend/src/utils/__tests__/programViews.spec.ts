import { describe, expect, it } from 'vitest'
import { EMPTY_FILTERS, activeCount, fromQuery, toQuery, type ProgramFilters } from '@/utils/programFilters'

describe('program directory filters and saved views', () => {
  it('turn asset type and scope changes into the directory query', () => {
    expect(toQuery({ ...EMPTY_FILTERS, assetType: 'WILDCARD', scope: 'changed7' })).toMatchObject({ asset_type: 'WILDCARD', changed_days: 7, review: undefined })
    expect(toQuery({ ...EMPTY_FILTERS, scope: 'review' })).toMatchObject({ changed_days: undefined, review: true })
    expect(activeCount({ ...EMPTY_FILTERS, assetType: 'URL', scope: 'changed30' })).toBe(2)
  })

  it('round-trip through a saved view', () => {
    const filters: ProgramFilters = { view: 'watched', search: 'acme', submissions: 'open', rewards: 'vdp', visibility: 'private', assetType: 'CIDR', scope: 'changed30', flags: ['safe_harbor'] }

    expect(fromQuery(toQuery(filters))).toEqual(filters)
    expect(fromQuery(toQuery(EMPTY_FILTERS))).toEqual(EMPTY_FILTERS)
    expect(fromQuery({ review: true }).scope).toBe('review')
  })
})
