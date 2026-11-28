/**
 * The menus of the proxy workbench objects: an Intruder attack and a
 * host in the Proxy sidebar, a saved History view, a Repeater tab and a
 * saved comparison.
 */

import type { AttackSummary } from '@/api/intruderTypes'
import type { HostSummary } from '@/api/types'
import { grouped, type MenuItem } from './types'

export type AttackAction = 'open' | 'rename' | 'pause' | 'resume' | 'cancel' | 'duplicate' | 'link' | 'attach' | 'delete'

export type HostAction = 'filter' | 'clear' | 'scope' | 'unscope' | 'exclude' | 'scan' | 'copy' | 'browse'

export type TabAction = 'rename' | 'duplicate' | 'link' | 'attach' | 'close' | 'reopen'

export type ComparisonAction = 'open' | 'rename' | 'pin' | 'note' | 'link' | 'attach' | 'delete'

export type ViewAction = 'open' | 'rename' | 'pin' | 'delete'

/**
 * An attack: open, rename, the lifecycle moves its status allows
 * (start stays on the attack page, which checks it first), duplicate,
 * reference it, and delete.
 */
export function attackMenu(attack: AttackSummary): MenuItem<AttackAction>[] {
  const live = attack.status === 'running' || attack.status === 'paused'

  return grouped<AttackAction>(
    [
      { id: 'open', label: attack.status === 'draft' ? 'Open to set up' : 'Open', icon: 'crosshair', shortcut: '↵' },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'duplicate', label: 'Duplicate as draft', icon: 'copy' },
    ],
    [
      attack.status === 'running' && { id: 'pause', label: 'Pause', icon: 'pause' },
      attack.status === 'paused' && { id: 'resume', label: 'Resume', icon: 'play', disabled: attack.active },
      live && { id: 'cancel', label: 'Cancel', icon: 'stop' },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [{ id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

/**
 * A host seen in history: filter History to it (or clear that filter),
 * change its scope, scan it, copy it or open it.
 */
export function hostMenu(host: HostSummary, filtered: boolean): MenuItem<HostAction>[] {
  return grouped<HostAction>(
    [
      filtered ? { id: 'clear', label: 'Show all hosts', icon: 'filter' } : { id: 'filter', label: 'Show only this host', icon: 'filter', shortcut: '↵' },
      { id: 'scan', label: `Scan ${host.host}…`, icon: 'scan', handoff: true },
      { id: 'browse', label: 'Open in browser', icon: 'external' },
    ],
    [
      host.in_scope ? { id: 'unscope', label: 'Remove from scope', icon: 'target' } : { id: 'scope', label: 'Add to scope', icon: 'target' },
      { id: 'exclude', label: 'Exclude from scope', icon: 'close' },
    ],
    [{ id: 'copy', label: 'Copy host', icon: 'copy' }],
  )
}

/**
 * A Repeater tab: rename, duplicate, reference it, close it, or reopen
 * the last closed tab.
 */
export function tabMenu(): MenuItem<TabAction>[] {
  return grouped<TabAction>(
    [
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'duplicate', label: 'Duplicate', icon: 'copy' },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [
      { id: 'close', label: 'Close', icon: 'close', shortcut: 'Alt W' },
      { id: 'reopen', label: 'Reopen closed', icon: 'undo', shortcut: 'Alt ⇧T' },
    ],
  )
}

/**
 * A saved comparison: open, rename, pin, its note, reference it, and
 * delete.
 */
export function comparisonMenu(pinned: boolean): MenuItem<ComparisonAction>[] {
  return grouped<ComparisonAction>(
    [
      { id: 'open', label: 'Open', icon: 'layers', shortcut: '↵' },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'pin', label: pinned ? 'Unpin' : 'Pin to top', icon: 'star' },
      { id: 'note', label: 'Edit note…', icon: 'comment', handoff: true },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [{ id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

/**
 * A saved History view: open, rename, pin to Traffic, and delete.
 */
export function viewMenu(pinned: boolean): MenuItem<ViewAction>[] {
  return grouped<ViewAction>(
    [
      { id: 'open', label: 'Open', icon: 'filter', shortcut: '↵' },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'pin', label: pinned ? 'Unpin' : 'Pin to Traffic', icon: 'star' },
    ],
    [{ id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}
