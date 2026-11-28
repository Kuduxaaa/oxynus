/**
 * Shared panels whose state several components read and change: the
 * sidebar is resized from its own edge and toggled from the rail and the
 * Ctrl+B shortcut, and the agent panel from its edge, the rail, Ctrl+.
 * and every "Attach to conversation" action, so all of them must use the
 * same instance.
 *
 * The sidebar is a drawer over the page in a narrow window, and also
 * while the agent panel is open in a window below 1440px, where it yields
 * so the page is not squeezed between three columns
 * (`utils/shellLayout`). A drawer is closed by default, opened by the
 * same toggle, and closed again after navigating or when the sidebar
 * docks again. That open state is not remembered, so the saved sidebar
 * preference stays exactly as the user left it.
 */

import { computed, ref, watch, type ComputedRef } from 'vue'
import { sidebarIsDrawer } from '@/utils/shellLayout'
import { useResizable, type Resizable } from './useResizable'
import { useViewport } from './useViewport'

export interface SidebarPanel extends Resizable {
  drawer: ComputedRef<boolean>
}

let sidebar: SidebarPanel | null = null

let agent: Resizable | null = null

const drawerOpen = ref(false)

const agentHosted = ref(true)

/**
 * The sidebar's drawer behaviour on top of its resizable state.
 */
function asDrawer(base: Resizable): SidebarPanel {
  const { narrow, tight } = useViewport()
  const agentPanel = useAgentPanel()

  const drawer = computed<boolean>(() => sidebarIsDrawer({
    narrow:     narrow.value,
    tight:      tight.value,
    agentShown: agentHosted.value && !agentPanel.collapsed.value,
  }))

  watch(drawer, () => { drawerOpen.value = false })

  return {
    ...base,
    drawer,
    collapsed: computed<boolean>(() => drawer.value ? !drawerOpen.value : base.collapsed.value),
    width:     computed<number>(() => drawer.value ? (drawerOpen.value ? base.size.value : 0) : base.width.value),
    presence:  computed<number>(() => drawer.value ? (drawerOpen.value ? 1 : 0) : base.presence.value),
    toggle:    () => (drawer.value ? (drawerOpen.value = !drawerOpen.value) : base.toggle()),
  }
}

/**
 * The sidebar between the navigation rail and the workspace sheet.
 */
export function useSidebarPanel(): SidebarPanel {
  sidebar ??= asDrawer(useResizable('sidebar', { initial: 260, min: 210, max: 420, collapsible: true }))

  return sidebar
}

/**
 * Close the sidebar drawer (a no-op while the sidebar is docked).
 */
export function closeSidebarDrawer(): void {
  drawerOpen.value = false
}

/**
 * Tell the shell whether the current page hosts the agent panel (every
 * page but the Agent page), so the sidebar only yields to a panel that
 * is actually on screen.
 */
export function setAgentPanelHosted(hosted: boolean): void {
  agentHosted.value = hosted
}

/**
 * The agent panel on the right of every page; closed until opened.
 */
export function useAgentPanel(): Resizable {
  agent ??= useResizable('agent', { initial: 400, min: 340, max: 640, collapsible: true, collapsed: true })

  return agent
}
