/**
 * The menu of a scan, for its row in the Scans sidebar and on a target's
 * page: open, cancel while it runs, run it again with the same engines,
 * copy its link, attach it, and delete once it finished (asked in the
 * row; its findings are kept).
 */

import { t } from '@/i18n'
import type { ScanRecord, ScanStatus } from '@/types'
import { grouped, type MenuItem } from './types'

export type ScanAction = 'open' | 'cancel' | 'rerun' | 'again' | 'target' | 'link' | 'attach' | 'delete'

const LIVE: ScanStatus[] = ['QUEUED', 'RUNNING']

export interface ScanMenuContext {
  inTarget: boolean
}

/**
 * Whether a scan can be deleted: finished, the rule of the scan page.
 */
export function scanFinished(status: ScanStatus): boolean {
  return !LIVE.includes(status) && status !== 'PAUSED'
}

export function scanMenu(scan: ScanRecord, context: ScanMenuContext = { inTarget: false }): MenuItem<ScanAction>[] {
  return grouped<ScanAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'scan', shortcut: '↵' },
      LIVE.includes(scan.status) && { id: 'cancel', label: t('menus.scan.cancel'), icon: 'stop' },
      scanFinished(scan.status) && { id: 'rerun', label: t('menus.scan.rerun'), icon: 'play' },
      { id: 'again', label: t('menus.scan.again'), icon: 'refresh', handoff: true },
      !context.inTarget && { id: 'target', label: t('menus.scan.target'), icon: 'target' },
    ],
    [
      { id: 'link', label: t('menus.common.copyLink'), icon: 'note' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [scanFinished(scan.status) && { id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

export type ComparedAction = 'open'

export function comparedMenu(hasFinding: boolean): MenuItem<ComparedAction>[] {
  return grouped<ComparedAction>([{ id: 'open', label: t('menus.common.open'), icon: 'bug', shortcut: '↵', disabled: !hasFinding }])
}
