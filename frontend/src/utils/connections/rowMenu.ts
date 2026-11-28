/**
 * The actions of one connection, built once for both its ⋯ menu and its
 * right-click menu: edit, then test and enable or disable for a model
 * provider, rotate and disconnect for a Bridge token, then delete or
 * revoke (which asks again in the row). A revoked or expired token has
 * no actions. Pure, so the list is tested.
 */

import { t } from '@/i18n'
import type { ConnectionRow } from './unified'

export type RowAction = 'edit' | 'test' | 'enable' | 'disable' | 'rotate' | 'disconnect' | 'confirm'

export interface RowMenuItem {
  action:     RowAction
  label:      string
  danger?:    boolean
  separated?: boolean
}

const ONLINE = new Set(['connected', 'connecting', 'degraded'])

/**
 * Whether an agent of the row is connected now.
 */
export function rowOnline(row: ConnectionRow): boolean {
  return row.agents.some((agent) => ONLINE.has(agent.status))
}

/**
 * Whether the row is a token that can no longer be used.
 */
export function rowDead(row: ConnectionRow): boolean {
  return row.token !== null && row.token.status !== 'active'
}

/**
 * The menu items of a row, in order.
 */
export function rowMenu(row: ConnectionRow): RowMenuItem[] {
  if (rowDead(row)) {
    return []
  }

  if (row.provider) {
    return [
      { action: 'edit',    label: t('common.actions.edit') },
      { action: 'test',    label: t('connections.overview.menu.test') },
      row.provider.enabled ? { action: 'disable', label: t('common.actions.disable') } : { action: 'enable', label: t('common.actions.enable') },
      { action: 'confirm', label: t('common.actions.deleteEll'), danger: true, separated: true },
    ]
  }

  return [
    { action: 'edit',    label: t('connections.overview.menu.editPermissions') },
    { action: 'rotate',  label: t('connections.overview.menu.rotate') },
    ...(rowOnline(row) ? [{ action: 'disconnect' as const, label: t('connections.overview.menu.disconnect') }] : []),
    { action: 'confirm', label: t('connections.overview.menu.revoke'), danger: true, separated: true },
  ]
}
