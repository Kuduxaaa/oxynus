/**
 * How the shell shares the window between the sidebar, the page and
 * the agent panel. Pure so the rules can be tested without a browser.
 *
 * The sidebar is docked (it narrows the page) or a drawer (it slides
 * over the page and is closed until opened). It is a drawer in a narrow
 * window, and it yields the same way while the agent panel is open in
 * a window below `SIDEBAR_YIELD_BELOW`, so the page keeps its room
 * between three columns. Yielding never touches the saved sidebar
 * preference: close the agent panel or widen the window and the sidebar
 * is docked again exactly as the user left it.
 */

export const SIDEBAR_YIELD_BELOW = 1440

export interface ShellRoom {
  narrow:     boolean
  tight:      boolean
  agentShown: boolean
}

/**
 * Whether the sidebar is a drawer over the page instead of docked.
 */
export function sidebarIsDrawer(room: ShellRoom): boolean {
  return room.narrow || (room.tight && room.agentShown)
}
