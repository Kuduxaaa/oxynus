/**
 * Shared panels whose state several components read and change: the
 * channel list is resized from its own edge and toggled from its footer
 * and the Ctrl+B shortcut, and the agent panel from its edge, the rail,
 * Ctrl+. and every "Attach to conversation" action, so all of them must
 * use the same instance.
 */

import { useResizable, type Resizable } from './useResizable'

let sidebar: Resizable | null = null

let agent: Resizable | null = null

/**
 * The channel list beside the vault column, holding the modules and the
 * current page's own list.
 */
export function useSidebarPanel(): Resizable {
  sidebar ??= useResizable('sidebar', { initial: 260, min: 220, max: 420, collapsible: true })

  return sidebar
}

/**
 * The agent panel on the right of every page; closed until opened.
 */
export function useAgentPanel(): Resizable {
  agent ??= useResizable('agent', { initial: 400, min: 340, max: 640, collapsible: true, collapsed: true })

  return agent
}
