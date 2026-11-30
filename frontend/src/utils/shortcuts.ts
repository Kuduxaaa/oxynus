/**
 * The keyboard shortcuts of the interface in one place: the global keys
 * the layout binds, the "G then key" page chords of the rail, the keys
 * every object list shares and the editing keys. The rail, the palette
 * and the Keyboard shortcuts sheet read their keys from here, so what is
 * shown is what is bound. `Mod` is ⌘ on macOS and Ctrl elsewhere.
 */

import { type MessageKey, t } from '@/i18n'
import { PLANNED, PRIMARY, SETTINGS } from '@/utils/navItems'

export type ShortcutGroup = 'general' | 'navigate' | 'lists' | 'editing'

export interface Shortcut {
  id:    string
  group: ShortcutGroup
  keys:  string[]
  label: string
}

export const SHORTCUT_GROUPS: ShortcutGroup[] = ['general', 'navigate', 'lists', 'editing']

export const IS_MAC = typeof navigator !== 'undefined' && /mac/i.test(navigator.platform)

/**
 * A shortcut whose label follows the interface language.
 */
function entry(id: string, group: ShortcutGroup, keys: string[], key: MessageKey): Shortcut {
  return { id, group, keys, get label() { return t(key) } }
}

/**
 * The keys of a shortcut as shown on this platform.
 */
export function keysText(keys: string[], mac: boolean = IS_MAC): string {
  return keys.map((key) => (key === 'Mod' ? (mac ? '⌘' : 'Ctrl') : key === 'Alt' && mac ? '⌥' : key)).join(' ')
}

const FIXED: Shortcut[] = [
  entry('palette',   'general', ['Mod', 'K'],      'shell.shortcuts.palette'),
  entry('sidebar',   'general', ['Mod', 'B'],      'shell.shortcuts.sidebar'),
  entry('agent',     'general', ['Mod', '.'],      'shell.shortcuts.agent'),
  entry('shortcuts', 'general', ['?'],             'shell.shortcuts.sheet'),
  entry('escape',    'general', ['Esc'],           'shell.shortcuts.escape'),
  entry('move',      'lists',   ['↑', '↓'],        'shell.shortcuts.move'),
  entry('open',      'lists',   ['↵'],             'shell.shortcuts.open'),
  entry('menu',      'lists',   ['Shift', 'F10'],  'shell.shortcuts.menu'),
  entry('rename',    'lists',   ['F2'],            'shell.shortcuts.rename'),
  entry('delete',    'lists',   ['Del'],           'shell.shortcuts.delete'),
  entry('save',      'editing', ['Mod', 'S'],      'shell.shortcuts.save'),
  entry('find',      'editing', ['Mod', 'F'],      'shell.shortcuts.find'),
  entry('layout',    'editing', ['Alt', 'L'],      'shell.shortcuts.layout'),
]

/**
 * Every shortcut, the page chords taken from the rail's items.
 */
export function shortcuts(): Shortcut[] {
  const pages = [...PRIMARY, ...PLANNED, SETTINGS].map<Shortcut>((item) => ({
    id:    `go-${item.id}`,
    group: 'navigate',
    keys:  item.shortcut.split(' '),
    get label() { return t('shell.shortcuts.goTo', { page: item.label }) },
  }))

  return [...FIXED.filter((item) => item.group === 'general'), ...pages, ...FIXED.filter((item) => item.group !== 'general')]
}

/**
 * The shown keys of one shortcut by id.
 */
export function shortcutKeys(id: string, mac: boolean = IS_MAC): string {
  const found = FIXED.find((item) => item.id === id)

  return found ? keysText(found.keys, mac) : ''
}
