import { describe, expect, it } from 'vitest'
import type { ScopeItem } from '@/api/bountyTypes'
import { bountyLabel, changeLine, itemLine } from '../bounty'

const item: ScopeItem = { provider_id: '1', asset_type: 'URL', identifier: 'a.test', in_scope: true, bounty: null, instruction: null, max_severity: 'high', updated_at: null }

describe('bounty words', () => {
  it('never reads unknown as permission', () => {
    expect(itemLine(item)).toBe('In scope · bounty not stated · up to high')
    expect(itemLine({ ...item, in_scope: false, bounty: false, max_severity: null })).toBe('Out of scope · not eligible for bounty')
    expect(bountyLabel(null)).toBe('Bounty unknown')
  })

  it('describes changed fields', () => {
    expect(changeLine({ provider_id: '1', identifier: 'a.test', fields: { in_scope: [false, true], bounty: [null, true] } })).toBe('scope: out → in · bounty: unknown → eligible')
  })
})
