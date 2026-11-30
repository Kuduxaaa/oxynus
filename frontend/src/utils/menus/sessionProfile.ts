/**
 * The menu of a test account row: check it now (when it has a check
 * request), edit it, delete it (confirmed in the row).
 */

import type { SessionProfile } from '@/api/sessionProfileTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type SessionProfileAction = 'check' | 'edit' | 'delete'

export function sessionProfileMenu(profile: SessionProfile): MenuItem<SessionProfileAction>[] {
  return grouped<SessionProfileAction>(
    [
      { id: 'check', label: t('vaults.sessions.check'), icon: 'refresh', disabled: !profile.check },
      { id: 'edit', label: t('vaults.sessions.edit'), icon: 'decoder', handoff: true },
    ],
    [{ id: 'delete', label: t('vaults.sessions.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}
