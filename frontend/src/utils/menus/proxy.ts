/**
 * The menus of the proxy workbench objects: an Intruder attack and a
 * host in the Proxy sidebar, a saved History view, a Repeater tab and a
 * saved comparison.
 */

import { t } from '@/i18n'
import type { AttackSummary } from '@/api/intruderTypes'
import type { HostSummary } from '@/api/types'
import { grouped, type MenuItem } from './types'

export type AttackAction = 'open' | 'rename' | 'pause' | 'resume' | 'cancel' | 'duplicate' | 'link' | 'attach' | 'delete'

export type HostAction = 'filter' | 'clear' | 'scope' | 'unscope' | 'exclude' | 'scan' | 'copy' | 'browse'

export type TabAction = 'rename' | 'duplicate' | 'link' | 'attach' | 'close' | 'reopen'

export type ComparisonAction = 'open' | 'rename' | 'pin' | 'note' | 'finding' | 'link' | 'attach' | 'delete'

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
      { id: 'open', label: attack.status === 'draft' ? t('menus.proxy.openSetup') : t('menus.common.open'), icon: 'crosshair', shortcut: '↵' },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'duplicate', label: t('menus.proxy.dupDraft'), icon: 'copy' },
    ],
    [
      attack.status === 'running' && { id: 'pause', label: t('menus.proxy.pause'), icon: 'pause' },
      attack.status === 'paused' && { id: 'resume', label: t('menus.proxy.resume'), icon: 'play', disabled: attack.active },
      live && { id: 'cancel', label: t('menus.common.cancel'), icon: 'stop' },
    ],
    [
      { id: 'link', label: t('menus.common.copyLink'), icon: 'note' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [{ id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

/**
 * A host seen in history: filter History to it (or clear that filter),
 * change its scope, scan it, copy it or open it.
 */
export function hostMenu(host: HostSummary, filtered: boolean): MenuItem<HostAction>[] {
  return grouped<HostAction>(
    [
      filtered ? { id: 'clear', label: t('menus.proxy.allHosts'), icon: 'filter' } : { id: 'filter', label: t('menus.proxy.onlyHost'), icon: 'filter', shortcut: '↵' },
      { id: 'scan', label: t('menus.proxy.scanHost', { host: host.host }), icon: 'scan', handoff: true },
      { id: 'browse', label: t('menus.common.openInBrowser'), icon: 'external' },
    ],
    [
      host.in_scope ? { id: 'unscope', label: t('menus.proxy.unscope'), icon: 'target' } : { id: 'scope', label: t('menus.proxy.scope'), icon: 'target' },
      { id: 'exclude', label: t('menus.proxy.exclude'), icon: 'close' },
    ],
    [{ id: 'copy', label: t('menus.proxy.copyHost'), icon: 'copy' }],
  )
}

/**
 * A Repeater tab: rename, duplicate, reference it, close it, or reopen
 * the last closed tab.
 */
export function tabMenu(): MenuItem<TabAction>[] {
  return grouped<TabAction>(
    [
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'duplicate', label: t('menus.common.duplicate'), icon: 'copy' },
    ],
    [
      { id: 'link', label: t('menus.common.copyLink'), icon: 'note' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [
      { id: 'close', label: t('menus.common.close'), icon: 'close', shortcut: 'Alt W' },
      { id: 'reopen', label: t('menus.proxy.reopen'), icon: 'undo', shortcut: 'Alt ⇧T' },
    ],
  )
}

/**
 * A saved comparison: open, rename, pin, its note, reference it, and
 * delete.
 */
export function comparisonMenu(pinned: boolean, complete = true): MenuItem<ComparisonAction>[] {
  return grouped<ComparisonAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'layers', shortcut: '↵' },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'pin', label: pinned ? t('menus.common.unpin') : t('menus.proxy.pinTop'), icon: 'star' },
      { id: 'note', label: t('menus.proxy.editNote'), icon: 'comment', handoff: true },
    ],
    [{ id: 'finding', label: t('menus.proxy.newFinding'), icon: 'finding', handoff: true, disabled: !complete }],
    [
      { id: 'link', label: t('menus.common.copyLink'), icon: 'note' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [{ id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

/**
 * A saved History view: open, rename, pin to Traffic, and delete.
 */
export function viewMenu(pinned: boolean): MenuItem<ViewAction>[] {
  return grouped<ViewAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'filter', shortcut: '↵' },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'pin', label: pinned ? t('menus.common.unpin') : t('menus.proxy.pinTraffic'), icon: 'star' },
    ],
    [{ id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}
