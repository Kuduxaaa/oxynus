/**
 * Where a table's detail opens and how its parts share the space.
 *
 * `bottom` puts the detail under the table at full width, with the
 * request and the response side by side; `right` keeps it beside the
 * table. The chosen layout is a preference; the effective one also
 * depends on the room left: with the agent panel open and a narrow main
 * area, Bottom wins without overwriting the choice. These helpers are
 * pure so the decisions can be tested without a browser.
 */

export type DetailLayout = 'bottom' | 'right'

export interface LayoutRoom {
  chosen:    DetailLayout
  agentOpen: boolean
  width:     number
}

export interface EffectiveLayout {
  layout: DetailLayout
  forced: boolean
}

export interface RatioLimits {
  min:   number
  max:   number
  reset: number
}

export const NARROW_MAIN = 1100

export const NARROW_DETAIL = 900

export const TABLE_SPLIT: RatioLimits = { min: 0.2, max: 0.8, reset: 0.55 }

export const MESSAGE_SPLIT: RatioLimits = { min: 0.25, max: 0.75, reset: 0.5 }

export const TABLE_MIN_HEIGHT = 120

export const DETAIL_MIN_HEIGHT = 200

/**
 * The layout actually shown: the chosen one, unless the agent panel is
 * open and the main area is narrower than `NARROW_MAIN`, where Right
 * would squeeze the table; then Bottom, marked as forced. A width of 0
 * means not measured yet and keeps the choice.
 */
export function effectiveLayout(room: LayoutRoom): EffectiveLayout {
  const squeezed = room.chosen === 'right' && room.agentOpen && room.width > 0 && room.width < NARROW_MAIN

  return squeezed ? { layout: 'bottom', forced: true } : { layout: room.chosen, forced: false }
}

/**
 * Whether the request and the response fit side by side in a detail of
 * this width, or must share it as tabs. Unmeasured (0) counts as wide.
 */
export function sideBySide(width: number): boolean {
  return width === 0 || width >= NARROW_DETAIL
}

/**
 * Keep a stored share inside its limits; anything that is not a finite
 * number (a damaged preference) falls back to the reset value.
 */
export function clampRatio(value: number, limits: RatioLimits): number {
  if (!Number.isFinite(value)) {
    return limits.reset
  }

  return Math.min(limits.max, Math.max(limits.min, value))
}

/**
 * The other layout, for the toggle and its shortcut.
 */
export function otherLayout(layout: DetailLayout): DetailLayout {
  return layout === 'bottom' ? 'right' : 'bottom'
}

/**
 * A stored layout read back, with anything unknown treated as Bottom,
 * the default.
 */
export function parseLayout(value: unknown): DetailLayout {
  return value === 'right' ? 'right' : 'bottom'
}

/**
 * The layout shortcut, Alt+L, matched on the physical key so it also
 * works where Alt changes the typed character (macOS).
 */
export function isLayoutShortcut(event: Pick<KeyboardEvent, 'altKey' | 'ctrlKey' | 'metaKey' | 'shiftKey' | 'code'>): boolean {
  return event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey && event.code === 'KeyL'
}
