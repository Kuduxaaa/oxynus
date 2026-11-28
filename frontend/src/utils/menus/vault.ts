/**
 * The menu of a vault in the Vaults list: open it (it becomes the
 * active vault), rename it in place, copy its program domain, open its
 * program page, attach it, and delete it (asked in the row).
 */

import type { Vault } from '@/types'
import { grouped, type MenuItem } from './types'

export type VaultAction = 'open' | 'rename' | 'domain' | 'program' | 'attach' | 'delete'

export function vaultMenu(vault: Vault, active: boolean): MenuItem<VaultAction>[] {
  return grouped<VaultAction>(
    [
      { id: 'open', label: active ? 'Open (active vault)' : 'Switch to this vault', icon: 'vault', shortcut: '↵', disabled: active },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
    ],
    [
      { id: 'domain', label: 'Copy program domain', icon: 'copy' },
      vault.program_url ? { id: 'program', label: 'Open program page', icon: 'external' } : null,
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [
      { id: 'delete', label: 'Delete vault…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}
