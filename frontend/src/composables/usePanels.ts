/**
 * Shared panels whose state several components read and change: the
 * sidebar is resized from its own edge and toggled from the rail and the
 * Ctrl+B shortcut, and the agent panel from its edge, the rail, Ctrl+J
 * and every "Attach to conversation" action, so all of them must use the
 * same instance.
 *
 * In a narrow window the sidebar is a drawer over the page: closed by
 * default, opened by the same toggle, closed again after navigating.
 * That open state is not remembered, so the desktop preference stays
 * as the user left it.
 */

import { computed, ref, watch } from 'vue'
import { useResizable, type Resizable } from './useResizable'
import { useViewport } from './useViewport'

let sidebar: Resizable | null = null

let agent: Resizable | null = null

const drawerOpen = ref(false)

/**
 * The sidebar's drawer behaviour on top of its resizable state.
 */
function asDrawer(base: Resizable): Resizable {
  const { narrow } = useViewport()

  watch(narrow, () => { drawerOpen.value = false })

  return {
    ...base,
    collapsed: computed<boolean>(() => narrow.value ? !drawerOpen.value : base.collapsed.value),
    width:     computed<number>(() => narrow.value ? (drawerOpen.value ? base.size.value : 0) : base.width.value),
    presence:  computed<number>(() => narrow.value ? (drawerOpen.value ? 1 : 0) : base.presence.value),
    toggle:    () => (narrow.value ? (drawerOpen.value = !drawerOpen.value) : base.toggle()),
  }
}

/**
 * The sidebar between the navigation rail and the workspace sheet.
 */
export function useSidebarPanel(): Resizable {
  sidebar ??= asDrawer(useResizable('sidebar', { initial: 260, min: 210, max: 420, collapsible: true }))

  return sidebar
}

/**
 * Close the sidebar drawer (narrow windows only; a no-op otherwise).
 */
export function closeSidebarDrawer(): void {
  drawerOpen.value = false
}

/**
 * The agent panel on the right of every page; closed until opened.
 */
export function useAgentPanel(): Resizable {
  agent ??= useResizable('agent', { initial: 400, min: 340, max: 640, collapsible: true, collapsed: true })

  return agent
}
