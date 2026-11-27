<script setup lang="ts">
/**
 * Navigation rail on the left edge of the window.
 *
 * Holds the torii logo, one button per workspace page, and at the bottom
 * the sidebar toggle, the command palette opener and the proxy switch,
 * whose light shows whether traffic is captured into this vault and which
 * starts or stops capture when clicked. Pages are also
 * reachable with "G then letter" chords, shown in each tooltip.
 */

import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PIcon from '../atoms/PIcon.vue'
import PToriiMark from '../atoms/PToriiMark.vue'
import PRailButton from '../molecules/PRailButton.vue'
import type { IconName } from '../icons/icon-paths'
import type { ViewKey } from '@/types'
import { useSidebarPanel } from '@/composables/usePanels'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'

interface NavItem {
  id:       ViewKey
  icon:     IconName
  label:    string
  path:     string
  shortcut: string
}

const PRIMARY: NavItem[] = [
  { id: 'vaults',     icon: 'vault',     label: 'Vaults',     path: '/',           shortcut: 'G V' },
  { id: 'proxy',      icon: 'proxy',     label: 'Proxy',      path: '/proxy',      shortcut: 'G P' },
  { id: 'targets',    icon: 'target',    label: 'Targets',    path: '/targets',    shortcut: 'G T' },
  { id: 'scans',      icon: 'scan',      label: 'Scans',      path: '/scans',      shortcut: 'G S' },
  { id: 'findings',   icon: 'bug',       label: 'Findings',   path: '/findings',   shortcut: 'G F' },
  { id: 'signatures', icon: 'signature', label: 'Signatures', path: '/signatures', shortcut: 'G I' },
  { id: 'payloads',   icon: 'payload',   label: 'Payloads',   path: '/payloads',   shortcut: 'G L' },
]

const PLANNED: NavItem[] = [
  { id: 'workflows', icon: 'workflow', label: 'Workflows', path: '/workflows', shortcut: 'G W' },
  { id: 'notes',     icon: 'note',     label: 'Notes',     path: '/notes',     shortcut: 'G N' },
]

const SETTINGS: NavItem = { id: 'settings', icon: 'settings', label: 'Settings', path: '/settings', shortcut: 'G ,' }

const CHORD_MS = 900

const route = useRoute()
const router = useRouter()
const proxy = useProxyStore()
const ui = useUiStore()
const sidebar = useSidebarPanel()

const isMac = /mac/i.test(navigator.platform)
const paletteKey = isMac ? '⌘ K' : 'Ctrl K'
const sidebarKey = isMac ? '⌘ B' : 'Ctrl B'

const activeId = computed<string>(() => {
  const segment = route.path.split('/')[1] ?? ''

  return segment === '' ? 'vaults' : segment
})

const proxyLabel = computed<string>(() => {
  const status = proxy.status

  if (!status?.running) {
    return 'Proxy stopped · click to capture'
  }

  return proxy.capturingHere
    ? `Capturing on ${status.host}:${status.port} · click to stop`
    : 'Capturing into another vault · click to capture here'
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

    const item = [...PRIMARY, ...PLANNED, SETTINGS].find((nav) => nav.shortcut.toLowerCase() === `g ${event.key.toLowerCase()}`)

    if (item) {
      event.preventDefault()
      go(item)
    }

    return
  }

  if (event.key.toLowerCase() === 'g') {
    chordUntil = Date.now() + CHORD_MS
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <nav class="p-rail" aria-label="Primary navigation">
    <RouterLink to="/" class="p-rail__logo" aria-label="Phantom home">
      <PToriiMark :size="24" />
    </RouterLink>

    <PRailButton
      v-for="item in PRIMARY"
      :key="item.id"
      :label="item.label"
      :shortcut="item.shortcut"
      :active="activeId === item.id"
      @click="go(item)"
    >
      <PIcon :name="item.icon" :size="18" />
    </PRailButton>

    <span class="p-rail__sep" />

    <PRailButton
      v-for="item in PLANNED"
      :key="item.id"
      :label="`${item.label} · planned`"
      :shortcut="item.shortcut"
      :active="activeId === item.id"
      @click="go(item)"
    >
      <PIcon :name="item.icon" :size="18" />
    </PRailButton>

    <span class="p-rail__spacer" />

    <PRailButton :label="SETTINGS.label" :shortcut="SETTINGS.shortcut" :active="activeId === SETTINGS.id" @click="go(SETTINGS)">
      <PIcon :name="SETTINGS.icon" :size="18" />
    </PRailButton>

    <PRailButton :label="sidebar.collapsed.value ? 'Show sidebar' : 'Hide sidebar'" :shortcut="sidebarKey" @click="sidebar.toggle()">
      <PIcon name="sidebar" :size="18" />
    </PRailButton>

    <PRailButton label="Search and commands" :shortcut="paletteKey" @click="ui.openPalette()">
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

.p-rail__sep {
  width: 20px;
  height: 1px;
  margin: 8px 0;
  background: var(--line);
}

.p-rail__spacer {
  flex: 1;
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
