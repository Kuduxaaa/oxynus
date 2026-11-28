/**
 * The menu of a vault in the Vaults list: open it (it becomes the
 * active vault), rename it in place, copy its program domain, open its
 * program page, attach it, and delete it (asked in the row).
 */

import { t } from '@/i18n'
import type { Vault } from '@/types'
import { grouped, type MenuItem } from './types'

export type VaultAction = 'open' | 'rename' | 'domain' | 'program' | 'attach' | 'delete'

export function vaultMenu(vault: Vault, active: boolean): MenuItem<VaultAction>[] {
  return grouped<VaultAction>(
    [
      { id: 'open', label: active ? t('menus.vault.openActive') : t('menus.vault.switchTo'), icon: 'vault', shortcut: '↵', disabled: active },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', handoff: true },
    ],
    [
      { id: 'domain', label: t('menus.vault.domain'), icon: 'copy' },
      vault.program_url ? { id: 'program', label: t('menus.vault.program'), icon: 'external' } : null,
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [
      { id: 'delete', label: t('menus.vault.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}
