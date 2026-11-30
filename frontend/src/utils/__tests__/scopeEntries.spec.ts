import { describe, expect, it } from 'vitest'
import type { ScopeEntry } from '@/api/types'
import { scopeEntryMenu } from '@/utils/menus/scopeEntry'
import { menuIds } from '@/utils/menus/types'
import { blankDetails, datesText, detailsOf, entryInput } from '@/utils/scopeEntries'

const entry: ScopeEntry = {
  id: 1, value: '*.example.com', kind: 'wildcard', effect: 'include', eligibility: 'eligible', source: 'manual',
  note: 'All subdomains', starts_on: '2026-12-01', ends_on: null, actor: 'user', created_at: '', in_effect: true,
}

describe('scope entry helpers', () => {
  it('sends blank details as nulls and keeps what was filled in', () => {
    expect(entryInput(' a.test ', 'include', blankDetails())).toEqual({ value: 'a.test', effect: 'include', kind: null, eligibility: 'unknown', note: null, starts_on: null, ends_on: null })
    expect(entryInput('com.x', 'exclude', { ...blankDetails(), kind: 'app', note: ' Store app ' })).toMatchObject({ kind: 'app', note: 'Store app' })
  })

  it('round-trips an entry through the form', () => {
    expect(detailsOf(entry)).toEqual({ kind: 'wildcard', eligibility: 'eligible', starts_on: '2026-12-01', ends_on: '', note: 'All subdomains' })
  })

  it('says when an entry applies', () => {
    expect(datesText({ starts_on: null, ends_on: null })).toBe('')
    expect(datesText(entry)).toContain('2026-12-01')
    expect(datesText({ starts_on: '2026-12-01', ends_on: '2026-12-31' })).toContain('2026-12-31')
  })

  it('has a menu with eligibility marks', () => {
    expect(menuIds(scopeEntryMenu(entry))).toEqual(['edit', 'eligibility', 'eligibility:eligible', 'eligibility:ineligible', 'eligibility:unknown', 'copy', 'remove'])
  })
})
