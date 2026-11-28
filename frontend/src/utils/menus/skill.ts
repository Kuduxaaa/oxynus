/**
 * The menu of a skill in the library: open, turn on or off, customize a
 * skill the user does not own (copy it into their library) or copy it
 * into the open vault, export its SKILL.md, copy its id, and delete one
 * the user owns (confirmed in the row).
 */

import type { SkillLibrary, SkillSummary } from '@/api/skillTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type SkillAction = 'open' | 'enable' | 'disable' | 'customize' | 'vault' | 'export' | 'copy' | 'delete'

export function skillMenu(skill: SkillSummary, library: SkillLibrary): MenuItem<SkillAction>[] {
  return grouped<SkillAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'skill', shortcut: '↵' },
      skill.enabled ? { id: 'disable', label: t('menus.skill.disable'), icon: 'pause' } : { id: 'enable', label: t('menus.skill.enable'), icon: 'play' },
    ],
    [
      skill.scope === 'builtin' && { id: 'customize', label: t('menus.skill.customize'), icon: 'copy' },
      library !== null && skill.scope !== 'vault' && { id: 'vault', label: t('menus.skill.copyToVault'), icon: 'vault' },
      { id: 'export', label: t('menus.skill.export'), icon: 'download' },
      { id: 'copy', label: t('menus.skill.copyId'), icon: 'copy' },
    ],
    [
      skill.scope !== 'builtin' && { id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}
