/**
 * How the message viewer fits a narrow pane, such as the request and
 * the response side by side under the history table. Pure, so the
 * rules are tested without a browser.
 *
 * A viewer below `NARROW_VIEWER` wraps long lines by default, so a body
 * never runs out of its pane; wrapping there is its own remembered
 * preference, so turning it off in a narrow pane does not change wide
 * viewers, and the other way round. Wider viewers keep long lines on
 * one row and scroll them inside the pane.
 *
 * The toolbar turns compact only when its tools would not fit on one
 * row (`fitToolbar`): the secrets toggle and Wrap become icons and the
 * secondary tools move into a ⋯ menu. It measures the full row while
 * it is shown and stays compact until the viewer is that wide again.
 */

export const NARROW_VIEWER = 460

export type WrapPreference = 'wrap' | 'wrapNarrow'

export interface ToolbarFit {
  compact: boolean
  needs:   number
}

export const FULL_TOOLBAR: ToolbarFit = { compact: false, needs: 0 }

/**
 * Whether a viewer of this width is narrow. Unmeasured (0) counts as wide.
 */
export function isNarrowViewer(width: number): boolean {
  return width > 0 && width < NARROW_VIEWER
}

/**
 * Which remembered wrap preference applies to a viewer of this width.
 */
export function wrapPreference(width: number): WrapPreference {
  return isNarrowViewer(width) ? 'wrapNarrow' : 'wrap'
}

/**
 * The toolbar's next state.
 *
 * Args:
 *     state: The current state.
 *     width: The toolbar's width in pixels (0 while not measured).
 *     natural: The width the full toolbar needs on one row, measured
 *         while it is shown; null while compact.
 */
export function fitToolbar(state: ToolbarFit, width: number, natural: number | null): ToolbarFit {
  if (width <= 0) {
    return state
  }

  if (!state.compact) {
    return natural !== null && natural > width ? { compact: true, needs: natural } : state
  }

  return width >= state.needs ? FULL_TOOLBAR : state
}
