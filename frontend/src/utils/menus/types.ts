/**
 * The shape of a row menu, shared by every list in Phantom: one list of
 * items per object kind, built by a pure function and rendered by
 * `PObjectMenu` as the row's right-click menu and, where the row has
 * one, its ⋯ dropdown. Builders live next to this file, one per kind.
 */

import type { IconName } from '@/components/icons/icon-paths'

export interface MenuItem<A extends string = string> {
  id:         A
  label:      string
  icon?:      IconName
  shortcut?:  string
  danger?:    boolean
  risky?:     boolean
  separated?: boolean
  disabled?:  boolean
  checked?:   boolean
  handoff?:   boolean
  children?:  MenuItem<A>[]
}

/**
 * The note reference of an object (`[[kind:id]]`), pasted into a note
 * to link it.
 */
export function noteRef(kind: string, id: number): string {
  return `[[${kind}:${id}]]`
}

/**
 * The items that are not hidden, with a separator before the first item
 * of each group after the first. Groups that end up empty disappear.
 */
export function grouped<A extends string>(...groups: (MenuItem<A> | false | null | undefined)[][]): MenuItem<A>[] {
  const items: MenuItem<A>[] = []

  for (const group of groups) {
    const present = group.filter((item): item is MenuItem<A> => Boolean(item))

    present.forEach((item, index) => items.push(index === 0 && items.length ? { ...item, separated: true } : item))
  }

  return items
}

/**
 * The ids of every item, submenus included, in order.
 */
export function menuIds<A extends string>(items: MenuItem<A>[]): A[] {
  return items.flatMap((item) => [item.id, ...(item.children ? menuIds(item.children) : [])])
}
