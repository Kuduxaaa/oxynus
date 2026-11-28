/**
 * The menu of a scan, for its row in the Scans sidebar and on a target's
 * page: open, cancel while it runs, run it again with the same engines,
 * copy its link, attach it, and delete once it finished (asked in the
 * row; its findings are kept).
 */

import type { ScanRecord, ScanStatus } from '@/types'
import { grouped, type MenuItem } from './types'

export type ScanAction = 'open' | 'cancel' | 'again' | 'target' | 'link' | 'attach' | 'delete'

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
      { id: 'open', label: 'Open', icon: 'scan', shortcut: '↵' },
      LIVE.includes(scan.status) && { id: 'cancel', label: 'Cancel scan', icon: 'stop' },
      { id: 'again', label: 'Run again…', icon: 'refresh', handoff: true },
      !context.inTarget && { id: 'target', label: 'Show target', icon: 'target' },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [scanFinished(scan.status) && { id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}
