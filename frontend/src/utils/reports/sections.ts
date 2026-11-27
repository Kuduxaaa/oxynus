/**
 * Moving sections in the outline: by keyboard (one step up or down) or
 * by dragging (to a drop index), always producing every id once.
 */

/**
 * The order after moving `id` by `delta` places, clamped to the ends;
 * null when it would not move.
 */
export function moveBy(ids: number[], id: number, delta: number): number[] | null {
  const from = ids.indexOf(id)

  if (from < 0) {
    return null
  }

  const to = Math.min(Math.max(from + delta, 0), ids.length - 1)

  return to === from ? null : moveTo(ids, from, to)
}

/**
 * The order after moving the item at `from` so it ends at `to`.
 */
export function moveTo(ids: number[], from: number, to: number): number[] {
  const next = [...ids]
  const [item] = next.splice(from, 1)

  if (item === undefined) {
    return ids
  }

  next.splice(Math.min(Math.max(to, 0), next.length), 0, item)

  return next
}

/**
 * The final index of a dragged item dropped before (or after) the row
 * at `over`, accounting for its own removal.
 */
export function dropIndex(from: number, over: number, after: boolean): number {
  const target = after ? over + 1 : over

  return target > from ? target - 1 : target
}

/**
 * Whether two orders are the same.
 */
export function sameOrder(a: number[], b: number[]): boolean {
  return a.length === b.length && a.every((id, index) => id === b[index])
}
