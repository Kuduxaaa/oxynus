/**
 * The menu of a target, for its row in the Targets sidebar: open, scan
 * (again with the last engines when it was scanned), open in the
 * browser, copy, attach, archive or restore, and delete (asked in the
 * row).
 */

import { t } from '@/i18n'
import type { Target } from '@/types'
import { grouped, type MenuItem } from './types'

export type TargetAction = 'open' | 'scan' | 'rescan' | 'browse' | 'copy' | 'link' | 'attach' | 'archive' | 'restore' | 'delete'

export interface TargetMenuContext {
  scanned:  boolean
  openable: boolean
}

export function targetMenu(target: Target, context: TargetMenuContext): MenuItem<TargetAction>[] {
  const archived = target.status === 'ARCHIVED'

  return grouped<TargetAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'target', shortcut: '↵' },
      { id: 'scan', label: t('menus.target.scan'), icon: 'scan', handoff: true },
      context.scanned && { id: 'rescan', label: t('menus.target.rescan'), icon: 'refresh', handoff: true },
      context.openable && { id: 'browse', label: t('menus.common.openInBrowser'), icon: 'external' },
    ],
    [
      { id: 'copy', label: t('menus.target.copy'), icon: 'copy' },
      { id: 'link', label: t('menus.common.copyLink'), icon: 'note' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [
      archived ? { id: 'restore', label: t('menus.common.restore'), icon: 'archive' } : { id: 'archive', label: t('menus.common.archive'), icon: 'archive' },
      { id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}
