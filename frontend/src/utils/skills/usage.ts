/**
 * The skills a conversation loaded, from its usage records: one entry
 * per skill (its latest version), the parts it received in the order
 * first loaded, and the tokens they cost together.
 */

import type { SkillScope, SkillUsage } from '@/api/skillTypes'

export interface UsedSkill {
  id:      string
  scope:   SkillScope
  version: string
  parts:   string[]
  tokens:  number
}

/**
 * Group usage records by skill, in the order each skill was first loaded.
 */
export function usedSkills(rows: SkillUsage[]): UsedSkill[] {
  const byId = new Map<string, UsedSkill>()

  for (const row of rows) {
    const known = byId.get(row.id)

    if (!known) {
      byId.set(row.id, { id: row.id, scope: row.scope, version: row.version, parts: [row.part], tokens: row.tokens })

      continue
    }

    known.version = row.version
    known.scope = row.scope
    known.tokens += row.tokens

    if (!known.parts.includes(row.part)) {
      known.parts.push(row.part)
    }
  }

  return [...byId.values()]
}
