/**
 * The menu of a target, for its row in the Targets sidebar: open, scan
 * (again with the last engines when it was scanned), open in the
 * browser, copy, attach, archive or restore, and delete (asked in the
 * row).
 */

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
      { id: 'open', label: 'Open', icon: 'target', shortcut: '↵' },
      { id: 'scan', label: 'Run scan…', icon: 'scan', handoff: true },
      context.scanned && { id: 'rescan', label: 'Re-scan with last engines…', icon: 'refresh', handoff: true },
      context.openable && { id: 'browse', label: 'Open in browser', icon: 'external' },
    ],
    [
      { id: 'copy', label: 'Copy identifier', icon: 'copy' },
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [
      archived ? { id: 'restore', label: 'Restore', icon: 'archive' } : { id: 'archive', label: 'Archive', icon: 'archive' },
      { id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}
