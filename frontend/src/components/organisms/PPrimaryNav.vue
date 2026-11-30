<script setup lang="ts">
/**
 * Navigation rail on the left edge of the window.
 *
 * Holds the torii logo, one button per workspace page, and at the bottom
 * the sidebar and agent panel toggles, the command palette opener and the proxy switch,
 * whose light shows whether traffic is captured into this vault and which
 * starts or stops capture when clicked. Settings carries a mark while
 * Diagnostics finds a warning or a failure, and then opens them. Pages are also
 * reachable with "G then letter" chords, shown in each tooltip.
 */

import PNotifications from '@/components/molecules/PNotifications.vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PIcon from '../atoms/PIcon.vue'
import PToriiMark from '../atoms/PToriiMark.vue'
import PRailButton from '../molecules/PRailButton.vue'
import { useArrowNavigation } from '@/composables/useArrowNavigation'
import { t } from '@/i18n'
import { useAgentPanel, useSidebarPanel } from '@/composables/usePanels'
import { useDiagnosticsStore } from '@/stores/diagnostics'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { LIBRARY, PLANNED, PRIMARY, SETTINGS, WORKSPACE, type NavItem } from '@/utils/navItems'
import { isKey } from '@/utils/keys'
import { shortcutKeys } from '@/utils/shortcuts'

const CHORD_MS = 900

const route = useRoute()
const router = useRouter()
const proxy = useProxyStore()
const ui = useUiStore()
const sidebar = useSidebarPanel()
const agentPanel = useAgentPanel()
const diagnostics = useDiagnosticsStore()

const paletteKey = shortcutKeys('palette')
const sidebarKey = shortcutKeys('sidebar')
const agentKey = shortcutKeys('agent')

const activeId = computed<string>(() => {
  const segment = route.path.split('/')[1] ?? ''

  return segment === '' ? 'vaults' : segment
})

const proxyLabel = computed<string>(() => {
  const status = proxy.status

  if (!status?.running) {
    return t('shell.rail.proxyOff')
  }

  return proxy.capturingHere
    ? t('shell.rail.proxyHere', { address: `${status.host}:${status.port}` })
    : t('shell.rail.proxyOther')
})

/**
 * Start capture into the active vault, stop it, or move it here.
 */
async function toggleProxy(): Promise<void> {
  try {
    await proxy.togglePause()
  } catch (error) {
    ui.fail(error)
  }
}

const settingsLabel = computed<string>(() => (diagnostics.attention ? t('shell.rail.settingsAttention', { state: t(`settings.diagnostics.state.${diagnostics.attention}`) }) : SETTINGS.label))

/**
 * Open Settings, at Diagnostics while something is wrong.
 */
function openSettings(): void {
  void router.push(diagnostics.attention ? { path: SETTINGS.path, query: { section: 'diagnostics' } } : SETTINGS.path)
}

let chordUntil = 0

function go(item: NavItem): void {
  void router.push(item.path)
}

/**
 * Whether a key event comes from a text field, where single-key shortcuts
 * must not fire.
 */
function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null

  return Boolean(element && (element.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(element.tagName)))
}

/**
 * The "G then letter" page shortcuts.
 */
function onKeydown(event: KeyboardEvent): void {
  if (event.metaKey || event.ctrlKey || event.altKey || isTyping(event.target)) {
    return
  }

  if (Date.now() < chordUntil) {
    chordUntil = 0

    const item = [...PRIMARY, ...PLANNED, SETTINGS].find((nav) => nav.shortcut.toLowerCase().startsWith('g ') && isKey(event, nav.shortcut.slice(2)))

    if (item) {
      event.preventDefault()
      go(item)
    }

    return
  }

  if (isKey(event, 'g')) {
    chordUntil = Date.now() + CHORD_MS
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  diagnostics.watchHealth()
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

const railRoot = ref<HTMLElement | null>(null)

useArrowNavigation(railRoot, 'a, button')
</script>

<template>
  <nav ref="railRoot" class="p-rail" :aria-label="t('shell.nav.label')">
    <RouterLink to="/" class="p-rail__logo" :aria-label="t('shell.nav.home')">
      <PToriiMark :size="24" />
    </RouterLink>

    <div class="p-rail__group" role="group" :aria-label="t('shell.rail.workspace')">
      <PRailButton
        v-for="item in WORKSPACE"
        :key="item.id"
        :label="item.label"
        :shortcut="item.shortcut"
        :active="activeId === item.id"
        @click="go(item)"
      >
        <PIcon :name="item.icon" :size="18" />
      </PRailButton>
    </div>

    <span class="p-rail__sep is-group" :title="t('shell.rail.library')" />

    <div class="p-rail__group" role="group" :aria-label="t('shell.rail.library')">
      <PRailButton
        v-for="item in LIBRARY"
        :key="item.id"
        :label="item.label"
        :shortcut="item.shortcut"
        :active="activeId === item.id"
        @click="go(item)"
      >
        <PIcon :name="item.icon" :size="18" />
      </PRailButton>
    </div>

    <span class="p-rail__sep" />

    <PRailButton
      v-for="item in PLANNED"
      :key="item.id"
      :label="t('shell.nav.planned', { label: item.label })"
      :shortcut="item.shortcut"
      :active="activeId === item.id"
      @click="go(item)"
    >
      <PIcon :name="item.icon" :size="18" />
    </PRailButton>

    <span class="p-rail__spacer" />

    <PNotifications />

    <PRailButton :label="settingsLabel" :shortcut="SETTINGS.shortcut" :active="activeId === SETTINGS.id" @click="openSettings">
      <span class="p-rail__badged">
        <PIcon :name="SETTINGS.icon" :size="18" />
        <span v-if="diagnostics.attention" class="p-rail__mark" :class="`is-${diagnostics.attention}`" />
      </span>
    </PRailButton>

    <PRailButton :label="sidebar.collapsed.value ? t('shell.rail.showSidebar') : t('shell.rail.hideSidebar')" :shortcut="sidebarKey" @click="sidebar.toggle()">
      <PIcon name="sidebar" :size="18" />
    </PRailButton>

    <PRailButton
      v-if="activeId !== 'agent'"
      :label="agentPanel.collapsed.value ? t('shell.rail.showAgent') : t('shell.rail.hideAgent')"
      :shortcut="agentKey"
      :active="!agentPanel.collapsed.value"
      @click="agentPanel.toggle()"
    >
      <PIcon name="inspector" :size="18" />
    </PRailButton>

    <PRailButton :label="t('shell.rail.palette')" :shortcut="paletteKey" @click="ui.openPalette()">
      <PIcon name="search" :size="18" />
    </PRailButton>

    <PRailButton :label="proxyLabel" @click="toggleProxy">
      <span class="p-rail__live" :class="{ 'is-on': proxy.capturingHere, 'is-other': proxy.status?.running && !proxy.capturingHere }" />
    </PRailButton>
  </nav>
</template>

<style scoped>
.p-rail {
  width: 60px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 16px 0 12px;
}

.p-rail__logo {
  display: inline-flex;
  margin-bottom: 18px;
  border-radius: var(--r-2);
  transition: transform var(--dur) var(--ease-out);
}

.p-rail__logo:hover {
  transform: translateY(-1px);
}

.p-rail__group {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: inherit;
}

.p-rail__sep.is-group {
  width: 24px;
  height: 2px;
  border-radius: 1px;
  margin: 10px 0;
  background: color-mix(in srgb, var(--fg) 14%, transparent);
}

.p-rail__sep {
  width: 20px;
  height: 1px;
  margin: 8px 0;
  background: var(--line);
}

.p-rail__spacer {
  flex: 1;
}

.p-rail__badged {
  position: relative;
  display: inline-flex;
}

.p-rail__mark {
  position: absolute;
  top: -3px;
  right: -4px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px var(--bg);
}

.p-rail__mark.is-warn {
  background: var(--warn);
}

.p-rail__mark.is-fail {
  background: var(--err);
}

.p-rail__live {
  position: relative;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-rail__live.is-other {
  background: var(--warn);
}

.p-rail__live.is-on {
  background: var(--accent);
}

.p-rail__live.is-on::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  opacity: 0;
  animation: p-rail-ping 2.4s var(--ease-out) infinite;
}

@keyframes p-rail-ping {
  0% {
    transform: scale(0.6);
    opacity: 0.7;
  }

  100% {
    transform: scale(1.6);
    opacity: 0;
  }
}
</style>
