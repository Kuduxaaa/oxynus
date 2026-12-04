/**
 * The menu of a match and replace rule: switch it on or off, duplicate
 * it, move it (rules run in order), remove it.
 */

import type { ReplaceRule } from '@/api/rewriteTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type ReplaceRuleAction = 'toggle' | 'duplicate' | 'up' | 'down' | 'remove'

export function replaceRuleMenu(rule: ReplaceRule, index: number, count: number): MenuItem<ReplaceRuleAction>[] {
  return grouped<ReplaceRuleAction>(
    [
      { id: 'toggle', label: rule.enabled ? t('menus.replaceRule.disable') : t('menus.replaceRule.enable'), icon: rule.enabled ? 'pause' : 'play' },
      { id: 'duplicate', label: t('menus.replaceRule.duplicate'), icon: 'copy' },
    ],
    [
      { id: 'up', label: t('menus.replaceRule.moveUp'), icon: 'chevron-up', disabled: index === 0 },
      { id: 'down', label: t('menus.replaceRule.moveDown'), icon: 'chevron-down', disabled: index === count - 1 },
    ],
    [{ id: 'remove', label: t('menus.replaceRule.remove'), icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}
