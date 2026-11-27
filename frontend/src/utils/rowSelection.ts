/**
 * Multi-selection of table rows by id, in the order the table shows them:
 * a click selects one row, Ctrl/Cmd toggles one, Shift extends from the
 * anchor across the visible order. Built on the payload list's index
 * selection so both lists behave the same.
 */

import { nextSelection } from './payloads'

export type SelectMode = 'single' | 'toggle' | 'range'

/**
 * The mode a pointer event asks for.
 */
export function selectMode(event: { shiftKey: boolean; ctrlKey: boolean; metaKey: boolean }): SelectMode {
  if (event.shiftKey) {
    return 'range'
  }

  return event.ctrlKey || event.metaKey ? 'toggle' : 'single'
}

/**
 * The selected ids after a click on `clicked`.
 *
 * Args:
 *     current: Selected ids.
 *     ordered: Ids in table order.
 *     clicked: The clicked id.
 *     anchor: The id the last plain or toggle click landed on.
 *     mode: How the click changes the selection.
 *
 * Returns:
 *     The new selection; ids no longer in the table are dropped.
 */
export function selectRows(current: Set<number>, ordered: number[], clicked: number, anchor: number | null, mode: SelectMode): Set<number> {
  const index = new Map(ordered.map((id, position) => [id, position]))
  const at = index.get(clicked)

  if (at === undefined) {
    return new Set(current)
  }

  const indices = new Set([...current].map((id) => index.get(id)).filter((value): value is number => value !== undefined))
  const anchorIndex = anchor === null ? null : index.get(anchor) ?? null
  const next = nextSelection(indices, at, anchorIndex, mode)

  return new Set([...next].map((position) => ordered[position]!).filter((id) => id !== undefined))
}

/**
 * For a set of selected rows, which tags every row has, some rows have, or
 * none has: drives the checkbox state of a batch tag menu.
 */
export function tagCoverage(rows: { tag_ids: number[] }[], tagId: number): 'all' | 'some' | 'none' {
  const carrying = rows.filter((row) => row.tag_ids.includes(tagId)).length

  if (!carrying) {
    return 'none'
  }

  return carrying === rows.length ? 'all' : 'some'
}

/**
 * The row an event happened on, from the nearest `[data-row]` element.
 */
export function rowFromEvent<T extends { id: number }>(event: Event, rows: T[]): T | null {
  const element = (event.target as HTMLElement).closest<HTMLElement>('[data-row]')
  const id = element ? Number(element.dataset.row) : NaN

  return rows.find((row) => row.id === id) ?? null
}
