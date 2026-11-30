/**
 * Selecting findings for bulk classification: Ctrl/Cmd+click toggles a
 * row, Shift+click selects the range from the last toggled row, in the
 * order the rows are shown. Pure functions.
 */

export interface SelectionState {
  ids:    Set<number>
  anchor: number | null
}

export function emptySelection(): SelectionState {
  return { ids: new Set(), anchor: null }
}

/**
 * The selection after a click on `id` with the given modifiers; `order`
 * is the shown rows' ids.
 */
export function clicked(state: SelectionState, id: number, order: number[], shift: boolean): SelectionState {
  if (shift && state.anchor !== null && order.includes(state.anchor)) {
    const from = order.indexOf(state.anchor)
    const to = order.indexOf(id)
    const [start, end] = from <= to ? [from, to] : [to, from]
    const ids = new Set(state.ids)

    for (const item of order.slice(start, end + 1)) {
      ids.add(item)
    }

    return { ids, anchor: state.anchor }
  }

  const ids = new Set(state.ids)

  if (ids.has(id)) {
    ids.delete(id)
  } else {
    ids.add(id)
  }

  return { ids, anchor: id }
}

/**
 * The selection kept to rows that are still shown.
 */
export function visibleOnly(state: SelectionState, order: number[]): SelectionState {
  const shown = new Set(order)

  return { ids: new Set([...state.ids].filter((id) => shown.has(id))), anchor: state.anchor !== null && shown.has(state.anchor) ? state.anchor : null }
}
