<script setup lang="ts">
/**
 * Sidebar between the navigation rail and the workspace sheet.
 *
 * The vault and the search field live in the channel list beside it
 * (`PChannelList`); here each page puts its own list under a section title, with an optional `action` slot (usually a
 * "+" button) and footer text. Its width is dragged from the right edge;
 * dragging it narrow collapses it, and dragging the same edge back out
 * (or Ctrl+B) brings it back. In a narrow window, and while the agent
 * panel is open in a window below 1440px (`usePanels`), it is a drawer
 * over the page instead: the rail or Ctrl+B opens it, and navigating,
 * Escape or a click beside it closes it.
 */

import PResizeHandle from '../atoms/PResizeHandle.vue'
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useArrowNavigation } from '@/composables/useArrowNavigation'
import { t } from '@/i18n'
import { closeSidebarDrawer, useSidebarPanel } from '@/composables/usePanels'

interface Props {
  title:   string
  footer?: string
}

defineProps<Props>()

const panel = useSidebarPanel()
const route = useRoute()

const sidebarRoot = ref<HTMLElement | null>(null)

useArrowNavigation(sidebarRoot, 'button.p-nav-row, button.p-proxy-nav__item')

watch(() => route.fullPath, closeSidebarDrawer)
</script>

<template>
  <aside
    ref="sidebarRoot"
    class="p-sidebar"
    :aria-label="t('shell.sidebar.label')"
    :class="{ 'is-collapsed': panel.collapsed.value, 'is-dragging': panel.dragging.value, 'is-drawer': panel.drawer.value }"
    @keydown.esc="panel.drawer.value && closeSidebarDrawer()"
    :style="{ width: `${panel.width.value}px` }"
  >
    <div v-if="panel.drawer.value && !panel.collapsed.value" class="p-sidebar__scrim" aria-hidden="true" @click="closeSidebarDrawer" />

    <div class="p-sidebar__clip" :inert="panel.collapsed.value && !panel.dragging.value">
      <div
        class="p-sidebar__inner"
        :style="{
          width: `${Math.max(panel.width.value, panel.size.value)}px`,
          opacity: panel.presence.value,
          transform: `translateX(${(panel.presence.value - 1) * 12}px)`,
        }"
      >
        <header class="p-sidebar__header">
          <span>{{ title }}</span>
          <slot name="action" />
        </header>

        <div class="p-sidebar__body">
          <slot />
        </div>

        <footer v-if="footer" class="p-sidebar__footer">{{ footer }}</footer>
      </div>
    </div>

    <PResizeHandle
      v-if="!panel.drawer.value"
      class="p-sidebar__handle"
      :panel="panel"
      edge="end"
      :label="panel.collapsed.value ? t('shell.sidebar.dragToShow') : t('shell.sidebar.resize')"
    />
  </aside>
</template>

<style scoped>
.p-sidebar {
  position: relative;
  flex-shrink: 0;
  min-height: 0;
  transition: width 320ms var(--ease-out);
}

.p-sidebar.is-drawer {
  position: fixed;
  top: 0;
  bottom: 0;
  left: var(--shell-nav, 60px);
  z-index: 40;
  background: var(--bg);
  box-shadow: 24px 0 60px var(--shade-4);
}

.p-sidebar.is-drawer.is-collapsed {
  box-shadow: none;
}

.p-sidebar__scrim {
  position: fixed;
  inset: 0 0 0 var(--shell-nav, 60px);
  z-index: -1;
  background: var(--scrim-soft);
}

.p-sidebar__clip {
  height: 100%;
  overflow: hidden;
}

.p-sidebar.is-collapsed .p-sidebar__handle {
  right: -8px;
}

.p-sidebar.is-dragging,
.p-sidebar.is-dragging .p-sidebar__inner {
  transition: none;
}

.p-sidebar__inner {
  height: 100%;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 14px 12px 10px 4px;
  overflow: hidden;
  transition:
    opacity 240ms var(--ease-out),
    transform 320ms var(--ease-out);
}

.p-sidebar__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 32px;
  margin-top: 2px;
  padding: 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
  flex-shrink: 0;
}

.p-sidebar__body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.p-sidebar__footer {
  padding: 10px 8px 0;
  border-top: 1px solid var(--line);
  font-size: var(--t-xs);
  color: var(--fg-faint);
  flex-shrink: 0;
}
</style>
