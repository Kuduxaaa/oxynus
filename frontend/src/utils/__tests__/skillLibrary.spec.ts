import { describe, expect, it } from 'vitest'
import type { SkillSummary } from '@/api/skillTypes'
import { menuIds } from '@/utils/menus/types'
import { skillMenu } from '@/utils/menus/skill'
import { editable, homeOf, skillLibrary } from '@/utils/skills/library'

function skill(scope: SkillSummary['scope'], extra: Partial<SkillSummary> = {}): SkillSummary {
  return {
    id: 'finding-validation', scope, vault_id: scope === 'vault' ? 7 : null, name: 'Finding validation', summary: '',
    category: 'finding-validation', version: '1.0.0', number: 1, enabled: true, library_enabled: true,
    read_only: scope === 'builtin', origin: 'builtin', author: 'Phantom', license: '', applies_to: {},
    requires_grants: [], checklist_count: 0, sections: [], flag_count: 0, shadows: [], updated_at: null, ...extra,
  }
}

describe('skill libraries', () => {
  it('saves a vault skill in its vault and every other skill in the global library', () => {
    expect(homeOf(skill('vault'))).toBe(7)
    expect(homeOf(skill('global'))).toBeNull()
    expect(homeOf(skill('builtin'))).toBeNull()
  })

  it('never lets a built-in skill be edited', () => {
    expect(editable(skill('builtin'))).toBe(false)
    expect(editable(skill('global'))).toBe(true)
    expect(editable(skill('vault'))).toBe(true)
  })

  it('builds export links for both trees, with a layer when asked', () => {
    expect(skillLibrary(null).exportUrl('x')).toBe('/api/v1/skills/x/export')
    expect(skillLibrary(3).exportUrl('x', 'builtin')).toBe('/api/v1/vaults/3/skills/x/export?scope=builtin')
  })
})

describe('skill menu', () => {
  it('offers customize for built-in skills and delete only for owned ones', () => {
    expect(menuIds(skillMenu(skill('builtin'), null))).toEqual(['open', 'disable', 'customize', 'export', 'copy'])
    expect(menuIds(skillMenu(skill('global', { enabled: false }), 4))).toEqual(['open', 'enable', 'vault', 'export', 'copy', 'delete'])
    expect(menuIds(skillMenu(skill('vault'), 7))).toEqual(['open', 'disable', 'export', 'copy', 'delete'])
  })
})
