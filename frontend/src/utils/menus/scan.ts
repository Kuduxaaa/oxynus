/**
 * The menu of a scan, for its row in the Scans sidebar and on a target's
 * page: open, pause or resume a running scan, cancel while it is active, run it again with the same engines,
 * copy its link, attach it, and delete once it finished (asked in the
 * row; its findings are kept).
 */

import { t } from '@/i18n'
import type { ScanRecord, ScanStatus } from '@/types'
import { grouped, type MenuItem } from './types'

export type ScanAction = 'open' | 'pause' | 'resume' | 'cancel' | 'rerun' | 'again' | 'target' | 'link' | 'attach' | 'delete'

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
      scan.status === 'RUNNING' && { id: 'pause', label: t('menus.scan.pause'), icon: 'pause' },
      scan.status === 'PAUSED' && { id: 'resume', label: t('menus.scan.resume'), icon: 'play' },
      (LIVE.includes(scan.status) || scan.status === 'PAUSED') && { id: 'cancel', label: t('menus.scan.cancel'), icon: 'stop' },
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

export type ScheduleAction = 'run' | 'pause' | 'resume' | 'delete'

/**
 * The menu of one scheduled scan.
 */
export function scheduleMenu(enabled: boolean): MenuItem<ScheduleAction>[] {
  return grouped<ScheduleAction>(
    [
      { id: 'run', label: t('menus.schedule.run'), icon: 'play' },
      enabled ? { id: 'pause', label: t('menus.schedule.pause'), icon: 'pause' } : { id: 'resume', label: t('menus.schedule.resume'), icon: 'play' },
    ],
    [{ id: 'delete', label: t('menus.schedule.delete'), icon: 'trash', danger: true }],
  )
}
