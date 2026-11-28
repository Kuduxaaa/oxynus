import { describe, expect, it } from 'vitest'
import type { SkillUsage } from '@/api/skillTypes'
import { usedSkills } from '@/utils/skills/usage'

function row(id: string, part: string, tokens: number, version = '1.0.0'): SkillUsage {
  return { conversation_id: 1, id, scope: 'builtin', number: 1, version, part, tokens, actor: 'agent', created_at: null }
}

describe('usedSkills', () => {
  it('groups parts per skill in first-loaded order and sums tokens', () => {
    const used = usedSkills([
      row('finding-validation', 'core', 400),
      row('severity', 'metadata', 40),
      row('finding-validation', 'section:evidence', 120),
      row('finding-validation', 'core', 400, '1.1.0'),
    ])

    expect(used.map((item) => item.id)).toEqual(['finding-validation', 'severity'])
    expect(used[0]).toMatchObject({ parts: ['core', 'section:evidence'], tokens: 920, version: '1.1.0' })
  })

  it('is empty without records', () => {
    expect(usedSkills([])).toEqual([])
  })
})
