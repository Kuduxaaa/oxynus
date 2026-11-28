/**
 * The menus of the tag page: a tag in the Tags sidebar (open, show in
 * History, rename, recolour, delete in the row) and an object that
 * carries the tag (open, copy its link, attach it).
 */

import type { Tag } from '@/api/annotationTypes'
import { TAG_COLORS } from '@/utils/tagColors'
import { grouped, type MenuItem } from './types'

export type TagAction = 'open' | 'history' | 'rename' | 'color' | `color:${string}` | 'delete'

export function tagMenu(tag: Tag): MenuItem<TagAction>[] {
  return grouped<TagAction>(
    [
      { id: 'open', label: 'Open', icon: 'tag', shortcut: '↵' },
      { id: 'history', label: 'Show in History', icon: 'proxy' },
    ],
    [
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'color', label: 'Colour', icon: 'dot', children: TAG_COLORS.map((color) => ({ id: `color:${color.value}` as const, label: color.label, checked: color.value === tag.color })) },
    ],
    [
      { id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}

export type TagObjectKind = 'flow' | 'target' | 'finding'

export type TagObjectAction = 'open' | 'link' | 'attach'

/**
 * An object on the tag page; one that is gone has nothing to act on.
 */
export function tagObjectMenu(available: boolean): MenuItem<TagObjectAction>[] {
  if (!available) {
    return []
  }

  return [
    { id: 'open', label: 'Open', icon: 'external', shortcut: '↵' },
    { id: 'link', label: 'Copy link', icon: 'note', separated: true },
    { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
  ]
}
