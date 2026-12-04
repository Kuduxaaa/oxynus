<script setup lang="ts">
/**
 * The channel list beside the vault column. The vault itself is named
 * once, by its tile in the vault column (whose menu opens its overview,
 * copies its domain, opens its program page and changes its look).
 *
 * Inside a vault it lists its modules in two groups: Research (overview, Proxy,
 * Targets, Scans, Assets) and Document (Findings, Notes, Files,
 * Reports). In Home it lists what every vault shares: the libraries and
 * the agent. Each group folds from its title, remembered on this device.
 * Below the groups comes the current page's own list (scan history,
 * workflows, notes...), which the page places here (`PSecondaryNav`), so
 * the shell has two columns beside the page, not three. The search field
 * opens the command palette. The footer is the proxy's state, which
 * starts, stops or moves capture into this vault when clicked, then the
 * channel list and agent panel toggles. The list is resized from its
 * right edge; Ctrl+B hides it and dragging the edge brings it back.
 * In a narrow window it sits in the navigation drawer at a fixed width
 * and its sidebar button closes the drawer.
 */

import { computed, ref } from 'vue'
import { useLocalStorage } from '@vueuse/core'
import PResizeHandle from '@/components/atoms/PResizeHandle.vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useArrowNavigation } from '@/composables/useArrowNavigation'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useAgentPanel, useSidebarPanel } from '@/composables/usePanels'
import { useNavDrawer } from '@/composables/useNavDrawer'
import { useViewport } from '@/composables/useViewport'
import { useShellPlace } from '@/composables/useShellPlace'
import { type MessageKey, t } from '@/i18n'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { HOME_SECTIONS, VAULT_SECTIONS, type NavItem, type NavSection } from '@/utils/navItems'
import { shortcutKeys } from '@/utils/shortcuts'
import { channelSignals, shortCount } from '@/utils/channelSignals'

const router = useRouter()
const ui = useUiStore()
const vaults = useVaultsStore()
const proxy = useProxyStore()
const sidebar = useSidebarPanel()
const agentPanel = useAgentPanel()
const menu = useObjectMenu()
const place = useShellPlace()
const drawer = useNavDrawer()
const { narrow } = useViewport()

const listHidden = computed<boolean>(() => !narrow.value && sidebar.collapsed.value)

/**
 * The footer's sidebar button: hides the list on a wide window, closes
 * the drawer on a narrow one.
 */
function hide(): void {
  if (narrow.value) {
    drawer.close()
  } else {
    sidebar.toggle()
  }
}

const paletteKey = shortcutKeys('palette')
const sidebarKey = shortcutKeys('sidebar')
const agentKey = shortcutKeys('agent')

const sections = computed<NavSection[]>(() => (place.home.value ? HOME_SECTIONS : VAULT_SECTIONS))

const folded = useLocalStorage<string[]>('phantom.channels.folded', [])

function fold(key: string): void {
  folded.value = folded.value.includes(key) ? folded.value.filter((item) => item !== key) : [...folded.value, key]
}

function label(item: NavItem): string {
  return item.id === 'vaults' ? t('shell.channels.overview') : item.label
}

const signals = computed(() => (place.home.value ? {} : channelSignals({ stats: vaults.active?.stats, capturing: proxy.capturingHere })))

const proxyState = computed<'off' | 'here' | 'other'>(() => {
  if (!proxy.status?.running) {
    return 'off'
  }

  return proxy.capturingHere ? 'here' : 'other'
})

const proxyTitle = computed<string>(() => ({
  off:   t('shell.channels.proxyOffShort'),
  here:  t('shell.channels.proxyOn'),
  other: t('shell.channels.proxyElsewhere'),
}[proxyState.value]))

const proxyAction = computed<string>(() => ({
  off:   t('shell.channels.actionStart'),
  here:  t('shell.channels.actionStop'),
  other: t('shell.channels.actionMove'),
}[proxyState.value]))

const proxyHint = computed<string>(() => {
  const status = proxy.status

  if (!status?.running) {
    return t('shell.rail.proxyOff')
  }

  return proxy.capturingHere ? t('shell.rail.proxyHere', { address: `${status.host}:${status.port}` }) : t('shell.rail.proxyOther')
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

/**
 * Open the active vault's program page in a new tab.
 */
function openProgram(): void {
  const url = vaults.active?.program_url

  if (url) {
    window.open(url, '_blank', 'noopener,noreferrer')
  }
}

const listRoot = ref<HTMLElement | null>(null)

useArrowNavigation(listRoot, 'a.p-channels__row')
</script>

<template>
  <aside
    class="p-channels"
    :class="{ 'is-collapsed': listHidden, 'is-dragging': sidebar.dragging.value, 'is-drawer': narrow }"
    :style="narrow ? undefined : { width: `${sidebar.width.value}px` }"
    :inert="listHidden && !sidebar.dragging.value"
    :aria-label="place.home.value ? t('shell.channels.home') : (vaults.active?.name ?? t('shell.vaults.none'))">

    <button type="button" class="p-channels__find" @click="ui.openPalette()">
      <PIcon name="search" :size="14" />
      <span>{{ t('shell.sidebar.find') }}</span>
      <kbd>{{ paletteKey }}</kbd>
    </button>

    <nav ref="listRoot" class="p-channels__body" :aria-label="t('shell.nav.label')">
      <section v-for="section in sections" :key="section.key" class="p-channels__section">
        <h2 class="p-channels__category">
          <button type="button" :aria-expanded="!folded.includes(section.key)" @click="fold(section.key)">
            <PIcon name="chevron-down" :size="11" class="p-channels__fold" />
            {{ t(`shell.channels.${section.key}` as MessageKey) }}
          </button>
        </h2>

        <RouterLink
          v-for="item in folded.includes(section.key) ? section.items.filter((nav) => place.view.value === nav.id) : section.items"
          :key="item.id"
          :to="item.path"
          class="p-channels__row"
          :class="{ 'is-active': place.view.value === item.id }"
          :aria-current="place.view.value === item.id ? 'page' : undefined"
        >
          <PIcon :name="item.icon" :size="16" class="p-channels__icon" />
          <span class="p-channels__label">{{ label(item) }}</span>
          <span v-if="signals[item.id]" class="p-channels__signal" :class="{ 'is-live': signals[item.id]?.live, 'is-hot': signals[item.id]?.hot }">
            <span v-if="signals[item.id]?.live" class="p-channels__signal-dot" aria-hidden="true" />
            <span v-if="signals[item.id]?.count !== undefined">{{ shortCount(signals[item.id]?.count ?? 0) }}</span>
            <span v-else class="sr-only">{{ t('shell.channels.live') }}</span>
          </span>
          <kbd class="p-channels__kbd">{{ item.shortcut }}</kbd>
        </RouterLink>
      </section>

      <div id="p-channel-page" class="p-channels__page" />
    </nav>

    <footer class="p-channels__foot">
      <Tooltip>
        <TooltipTrigger as-child>
          <button type="button" class="p-channels__proxy" :class="`is-${proxyState}`" @click="toggleProxy">
            <span class="p-channels__live" />
            <span class="p-channels__proxy-text">
              <span class="p-channels__proxy-title">{{ proxyTitle }}</span>
              <span v-if="proxy.status?.running" class="p-channels__proxy-sub">{{ proxy.status.host }}:{{ proxy.status.port }}</span>
              <span class="sr-only">, {{ proxyAction }}</span>
            </span>
          </button>
        </TooltipTrigger>

        <TooltipContent side="top">{{ proxyHint }}</TooltipContent>
      </Tooltip>

      <div class="p-channels__tools">
        <Tooltip>
          <TooltipTrigger as-child>
            <button type="button" class="p-channels__tool" :aria-label="listHidden ? t('shell.rail.showSidebar') : t('shell.rail.hideSidebar')" @click="hide">
              <PIcon name="sidebar" :size="16" />
            </button>
          </TooltipTrigger>

          <TooltipContent side="top">{{ listHidden ? t('shell.rail.showSidebar') : t('shell.rail.hideSidebar') }} <kbd>{{ sidebarKey }}</kbd></TooltipContent>
        </Tooltip>

        <Tooltip v-if="place.view.value !== 'agent' && !narrow">
          <TooltipTrigger as-child>
            <button
              type="button"
              class="p-channels__tool"
              :class="{ 'is-on': !agentPanel.collapsed.value }"
              :aria-label="agentPanel.collapsed.value ? t('shell.rail.showAgent') : t('shell.rail.hideAgent')"
              :aria-pressed="!agentPanel.collapsed.value"
              @click="agentPanel.toggle()"
            >
              <PIcon name="inspector" :size="16" />
            </button>
          </TooltipTrigger>

          <TooltipContent side="top">{{ agentPanel.collapsed.value ? t('shell.rail.showAgent') : t('shell.rail.hideAgent') }} <kbd>{{ agentKey }}</kbd></TooltipContent>
        </Tooltip>
      </div>
    </footer>

    <PResizeHandle
      v-if="!narrow"
      class="p-channels__handle"
      :panel="sidebar"
      edge="end"
      :label="sidebar.collapsed.value ? t('shell.sidebar.dragToShow') : t('shell.sidebar.resize')"
    />
  </aside>
</template>

<style scoped>
.p-channels {
  position: relative;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--bg-elev);
  box-shadow: inset -1px 0 0 var(--line-soft);
  transition: width 320ms var(--ease-out);
}

.p-channels.is-drawer {
  width: min(280px, calc(100vw - 120px));
}

.p-channels.is-dragging {
  transition: none;
}

.p-channels.is-collapsed > :not(.p-channels__handle) {
  visibility: hidden;
}

.p-channels.is-collapsed .p-channels__handle {
  right: -8px;
}

.p-channels > * {
  min-width: 0;
}

.p-channels__page:not(:empty) {
  margin-top: 14px;
  padding-top: 6px;
  border-top: 1px solid var(--line-soft);
}

.p-channels__fold {
  transition: transform var(--dur-fast) var(--ease);
}

.p-channels__category button[aria-expanded='false'] .p-channels__fold {
  transform: rotate(-90deg);
}

.p-channels__head {
  height: 56px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 0 8px;
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-channels__vault {
  width: 100%;
  height: 44px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 8px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-channels__vault:hover,
.p-channels__vault[data-state='open'] {
  background: var(--hover);
}

.p-channels__title {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  padding: 0 8px;
}

.p-channels__vault .p-channels__title {
  padding: 0;
}

.p-channels__name {
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--fg);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-channels__sub {
  font-size: 11.5px;
  color: var(--fg-faint);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-channels__chev {
  flex-shrink: 0;
  color: var(--fg-faint);
  transition: transform var(--dur) var(--ease-out);
}

.p-channels__vault[data-state='open'] .p-channels__chev {
  transform: rotate(180deg);
}

.p-channels__find {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  margin: 12px 10px 4px;
  padding: 0 8px 0 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  color: var(--fg-faint);
  font-size: 12.5px;
  text-align: left;
  transition:
    box-shadow var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-channels__find:hover {
  color: var(--fg-subtle);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-channels__find span {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-channels__find kbd {
  font-family: var(--font-sans);
  font-size: 10.5px;
  color: var(--fg-subtle);
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--fill-2);
}

.p-channels__body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 4px 8px 12px;
}

.p-channels__section + .p-channels__section {
  margin-top: 6px;
}

.p-channels__category {
  margin: 0;
  padding: 14px 4px 4px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-channels__category button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 4px;
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
  color: inherit;
}

.p-channels__category button:hover {
  color: var(--fg-muted);
}

.p-channels__row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 32px;
  padding: 0 8px;
  border-radius: var(--r-2);
  color: var(--fg-subtle);
  font-size: 13.5px;
  text-decoration: none;
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-channels__row + .p-channels__row {
  margin-top: 1px;
}

.p-channels__row:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-channels__row.is-active {
  background: var(--selected);
  color: var(--fg);
  font-weight: 500;
}

.p-channels__row.is-active .p-channels__icon {
  color: var(--accent-text);
}

.p-channels__row:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--focus);
}

.p-channels__icon {
  flex-shrink: 0;
  color: var(--fg-faint);
  transition: color var(--dur-fast) var(--ease);
}

.p-channels__row:hover .p-channels__icon {
  color: var(--fg-muted);
}

.p-channels__label {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-channels__kbd {
  font-family: var(--font-sans);
  font-size: 10px;
  color: var(--fg-faint);
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease);
}

.p-channels__row:hover .p-channels__kbd {
  opacity: 1;
}

.p-channels__signal {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex-shrink: 0;
  font-family: var(--font-sans);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: var(--fg-faint);
}

.p-channels__signal.is-hot {
  color: var(--accent-text);
}

.p-channels__signal-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ok);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--ok) 18%, transparent);
}

.p-channels__row:hover .p-channels__signal:not(.is-live) {
  display: none;
}

.p-channels__row:not(:hover) .p-channels__kbd {
  position: absolute;
  right: 8px;
}

.p-channels__foot {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 4px;
  height: 56px;
  padding: 0 8px;
  background: var(--bg-sunken);
  box-shadow: inset 0 1px 0 var(--line-soft);
}

.p-channels__proxy {
  flex: 1;
  min-width: 0;
  height: 40px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 8px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-channels__proxy:hover {
  background: var(--hover);
}

.p-channels__live {
  position: relative;
  flex-shrink: 0;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-channels__proxy.is-other .p-channels__live {
  background: var(--warn);
}

.p-channels__proxy.is-here .p-channels__live {
  background: var(--accent);
}

.p-channels__proxy.is-here .p-channels__live::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  opacity: 0;
  animation: p-channels-ping 2.4s var(--ease-out) infinite;
}

.p-channels__proxy-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.p-channels__proxy-title {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-channels__proxy-sub {
  font-family: var(--font-sans);
  font-variant-numeric: tabular-nums;
  font-size: 10.5px;
  color: var(--fg-faint);
}

.p-channels__tools {
  display: flex;
  gap: 2px;
}

.p-channels__tool {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-channels__tool:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-channels__tool.is-on {
  color: var(--accent-text);
}

.p-channels__tool:focus-visible,
.p-channels__proxy:focus-visible,
.p-channels__vault:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--focus);
}

@keyframes p-channels-ping {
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
