/**
 * Keyboard movement inside a list of focusable items (the rail, sidebar
 * lists, tool lists): arrows move one step and wrap, Home and End jump to
 * the ends. Keys that do not move focus return null so the browser keeps
 * its default behaviour.
 */

export type ListOrientation = 'vertical' | 'horizontal'

const KEYS: Record<ListOrientation, { prev: string; next: string }> = {
  vertical:   { prev: 'ArrowUp', next: 'ArrowDown' },
  horizontal: { prev: 'ArrowLeft', next: 'ArrowRight' },
}

/**
 * Index of the item to focus after a key press.
 *
 * Args:
 *   index: The focused item's index, or -1 when focus is outside the list.
 *   count: Number of items.
 *   key: `KeyboardEvent.key`.
 *   orientation: Which arrows move focus.
 *
 * Returns:
 *   The next index, or null when the key does not move focus.
 */
export function nextFocusIndex(index: number, count: number, key: string, orientation: ListOrientation = 'vertical'): number | null {
  if (count <= 0) {
    return null
  }

  const keys = KEYS[orientation]

  if (key === 'Home') {
    return 0
  }

  if (key === 'End') {
    return count - 1
  }

  if (key === keys.next) {
    return index < 0 ? 0 : (index + 1) % count
  }

  if (key === keys.prev) {
    return index < 0 ? count - 1 : (index - 1 + count) % count
  }

  return null
}
