<script setup lang="ts">
/**
 * Proxy page.
 *
 * The sidebar switches between the proxy tools (History, Intercept,
 * Repeater, Comparer, Timeline, Settings), the scope view and the hosts seen in
 * history. The sheet has one compact header with two independent
 * switches, capture and intercept, then the active tool. The repeater stays mounted (hidden with `v-show`) so its tabs
 * survive switching tools; requests reach it through its `open` method.
 */

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PProxyComparerPane from '@/components/organisms/PProxyComparerPane.vue'
import PProxyHistoryPane from '@/components/organisms/PProxyHistoryPane.vue'
import PProxyInterceptPane from '@/components/organisms/PProxyInterceptPane.vue'
import PProxyRepeaterPane from '@/components/organisms/PProxyRepeaterPane.vue'
import PProxySettings from '@/components/organisms/PProxySettings.vue'
import PProxyTimelinePane from '@/components/organisms/PProxyTimelinePane.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import type { IconName } from '@/components/icons/icon-paths'
import { useComparerStore } from '@/stores/comparer'
import { useInterceptStore } from '@/stores/intercept'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

type ProxyTool = 'history' | 'intercept' | 'repeater' | 'comparer' | 'timeline' | 'settings'

interface ToolItem {
  id:      ProxyTool
  label:   string
  icon:    IconName
  count?:  number
  urgent?: boolean
}

const CONFIRM_MS = 4000

const proxy = useProxyStore()
const intercept = useInterceptStore()
const comparer = useComparerStore()
const ui = useUiStore()
const vaults = useVaultsStore()

const tool = ref<ProxyTool>('history')
const scope = ref<'all' | 'in-scope'>('all')
const hostFilter = ref<string | null>(null)
const toggling = ref<boolean>(false)
const confirmingClear = ref<boolean>(false)
const clearing = ref<boolean>(false)
const repeater = ref<InstanceType<typeof PProxyRepeaterPane> | null>(null)

let confirmTimer: number | undefined

const tools = computed<ToolItem[]>(() => [
  { id: 'history',   label: 'History',   icon: 'layers',   count: proxy.items.length },
  { id: 'intercept', label: 'Intercept', icon: 'pause',    count: intercept.held.length, urgent: intercept.held.length > 0 },
  { id: 'repeater',  label: 'Repeater',  icon: 'refresh',  count: repeater.value?.count ?? 0 },
  { id: 'comparer',  label: 'Comparer',  icon: 'layers',   count: Number(Boolean(comparer.left)) + Number(Boolean(comparer.right)) },
  { id: 'timeline', label: 'Timeline', icon: 'scan' },
  { id: 'settings', label: 'Settings', icon: 'settings' },
])

const title = computed<string>(() => tools.value.find((item) => item.id === tool.value)?.label ?? 'Proxy')

const sortedHosts = computed(() => [...proxy.hosts].sort((a, b) => b.count - a.count))

const totalCount = computed<number>(() => proxy.hosts.reduce((sum, host) => sum + host.count, 0))

const inScopeCount = computed<number>(() =>
  proxy.hosts.filter((host) => host.in_scope).reduce((sum, host) => sum + host.count, 0),
)

const address = computed<string>(() => (proxy.status ? `${proxy.status.host}:${proxy.status.port}` : ''))

const runningElsewhere = computed<boolean>(() => Boolean(proxy.status?.running && !proxy.capturingHere))

const captureLabel = computed<string>(() => {
  if (!proxy.status) return 'Checking proxy'
  if (proxy.capturingHere) return 'Capturing'
  if (runningElsewhere.value) return 'Capturing into another vault'

  return 'Stopped'
})

const captureAction = computed<string>(() => {
  if (proxy.capturingHere) return 'Stop'

  return runningElsewhere.value ? 'Capture here' : 'Start'
})

onMounted(() => void intercept.load())

onBeforeUnmount(() => window.clearTimeout(confirmTimer))

async function toggleIntercept(): Promise<void> {
  try {
    await intercept.setOptions({ enabled: !intercept.enabled })
  } catch (error) {
    ui.fail(error)
  }
}

async function toggleCapture(): Promise<void> {
  toggling.value = true

  try {
    await proxy.togglePause()
  } catch (error) {
    ui.fail(error)
  } finally {
    toggling.value = false
  }
}

/**
 * First click arms the confirmation; it disarms itself after a few seconds.
 */
function armClear(): void {
  confirmingClear.value = true
  window.clearTimeout(confirmTimer)
  confirmTimer = window.setTimeout(() => (confirmingClear.value = false), CONFIRM_MS)
}

async function clearHistory(): Promise<void> {
  clearing.value = true

  try {
    const deleted = await proxy.clear()

    hostFilter.value = null
    ui.notify(`Cleared ${deleted} ${deleted === 1 ? 'request' : 'requests'}`)
  } catch (error) {
    ui.fail(error)
  } finally {
    clearing.value = false
    confirmingClear.value = false
    window.clearTimeout(confirmTimer)
  }
}

function pickHost(host: string | null): void {
  hostFilter.value = hostFilter.value === host ? null : host
  tool.value = 'history'
}

function pickScope(value: 'all' | 'in-scope'): void {
  scope.value = value
  hostFilter.value = null
  tool.value = 'history'
}

/**
 * Load the selected flow into the repeater, optionally sending it at once.
 */
function repeat(send: boolean): void {
  if (!proxy.detail || !repeater.value) {
    return
  }

  repeater.value.open(proxy.detail, send)
  tool.value = 'repeater'
}
</script>

<template>
  <PSecondaryNav title="Proxy">
    <nav class="p-proxy-nav" aria-label="Proxy tools">
      <button
        v-for="item in tools"
        :key="item.id"
        type="button"
        class="p-proxy-nav__item"
        :class="{ 'is-active': tool === item.id }"
        :aria-current="tool === item.id ? 'page' : undefined"
        @click="tool = item.id"
      >
        <PIcon :name="item.icon" :size="15" />
        <span>{{ item.label }}</span>
        <span v-if="item.urgent" class="p-proxy-nav__badge">{{ item.count }}</span>
        <span v-else-if="item.count" class="p-proxy-nav__count">{{ item.count.toLocaleString() }}</span>
      </button>
    </nav>

    <div class="p-proxy-group">
      <div class="p-proxy-group__label">Traffic</div>

      <button type="button" class="p-proxy-nav__item" :class="{ 'is-active': scope === 'all' && !hostFilter }" @click="pickScope('all')">
        <span>All traffic</span>
        <span class="p-proxy-nav__count">{{ totalCount.toLocaleString() }}</span>
      </button>

      <button type="button" class="p-proxy-nav__item" :class="{ 'is-active': scope === 'in-scope' && !hostFilter }" @click="pickScope('in-scope')">
        <span>In scope</span>
        <span class="p-proxy-nav__count">{{ inScopeCount.toLocaleString() }}</span>
      </button>
    </div>

    <div v-if="sortedHosts.length" class="p-proxy-group">
      <div class="p-proxy-group__label">Hosts <span>{{ sortedHosts.length }}</span></div>

      <button
        v-for="item in sortedHosts"
        :key="item.host"
        type="button"
        class="p-proxy-host"
        :class="{ 'is-active': hostFilter === item.host }"
        :title="item.in_scope ? item.host : `${item.host} · out of scope`"
        @click="pickHost(item.host)"
      >
        <span class="p-proxy-host__dot" :class="{ 'is-in': item.in_scope }" />
        <span class="p-proxy-host__name">{{ item.host }}</span>
        <span class="p-proxy-nav__count">{{ item.count.toLocaleString() }}</span>
      </button>
    </div>
  </PSecondaryNav>

  <PMainPanel>
    <header class="p-proxy-head">
      <h1 class="p-proxy-head__title">{{ title }}</h1>

      <button
        type="button"
        class="p-proxy-head__capture"
        :class="{ 'is-on': proxy.capturingHere, 'is-other': runningElsewhere }"
        :disabled="toggling || !vaults.active"
        :title="`${captureAction} capture`"
        @click="toggleCapture"
      >
        <span class="p-proxy-head__dot" />
        <span>{{ captureLabel }}</span>
        <span v-if="address" class="p-proxy-head__address">{{ address }}</span>
        <span class="p-proxy-head__action">{{ captureAction }}</span>
      </button>

      <button
        type="button"
        class="p-proxy-head__capture"
        :class="{ 'is-on': intercept.enabled }"
        :disabled="!intercept.options"
        :title="intercept.enabled ? 'Stop holding traffic' : 'Hold traffic for editing'"
        @click="toggleIntercept"
      >
        <span class="p-proxy-head__dot" />
        <span>Intercept {{ intercept.enabled ? 'on' : 'off' }}</span>
        <span v-if="intercept.held.length" class="p-proxy-head__held">{{ intercept.held.length }} held</span>
        <span class="p-proxy-head__action">{{ intercept.enabled ? 'Turn off' : 'Turn on' }}</span>
      </button>

      <span v-if="proxy.status?.error" class="p-proxy-head__error" :title="proxy.status.error">
        {{ proxy.status.error }}
      </span>

      <span class="p-proxy-head__spacer" />

      <template v-if="tool === 'history'">
        <template v-if="confirmingClear">
          <PButton variant="ghost" :disabled="clearing" @click="confirmingClear = false">Cancel</PButton>
          <PButton variant="accent" :disabled="clearing" @click="clearHistory">Delete all history</PButton>
        </template>

        <PButton v-else variant="ghost" :disabled="!proxy.items.length" @click="armClear">Clear history</PButton>
      </template>
    </header>

    <PProxyHistoryPane
      v-if="tool === 'history'"
      v-model:host="hostFilter"
      :in-scope-only="scope === 'in-scope'"
      @repeat="repeat"
      @compared="(full: boolean) => full && (tool = 'comparer')"
    />

    <PProxyInterceptPane v-else-if="tool === 'intercept'" />

    <PProxyComparerPane v-else-if="tool === 'comparer'" />

    <PProxyTimelinePane v-else-if="tool === 'timeline'" />

    <PProxySettings v-else-if="tool === 'settings'" />

    <PProxyRepeaterPane v-show="tool === 'repeater'" ref="repeater" />
  </PMainPanel>
</template>

<style scoped>
.p-proxy-nav {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-proxy-nav__item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 32px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-proxy-nav__item svg {
  color: var(--fg-faint);
}

.p-proxy-nav__item:hover:not(.is-planned) {
  background: var(--hover);
  color: var(--fg);
}

.p-proxy-nav__item.is-active {
  background: var(--active);
  color: var(--fg);
}

.p-proxy-nav__item.is-active svg {
  color: var(--fg-muted);
}

.p-proxy-nav__item.is-planned {
  color: var(--fg-faint);
  cursor: default;
}

.p-proxy-nav__count {
  margin-left: auto;
  font-size: 12px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-proxy-nav__badge {
  margin-left: auto;
  min-width: 20px;
  height: 18px;
  padding: 0 6px;
  border-radius: 9px;
  background: var(--accent);
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  animation: p-proxy-badge 1.8s var(--ease-in-out) infinite;
}

@keyframes p-proxy-badge {
  50% {
    box-shadow: 0 0 0 4px var(--accent-soft);
  }
}

.p-proxy-head__held {
  font-size: 11.5px;
  color: var(--accent);
  font-weight: 500;
}

.p-proxy-group {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 18px;
}

.p-proxy-group__label {
  display: flex;
  justify-content: space-between;
  padding: 0 8px 6px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-proxy-host {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 30px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-proxy-host:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-proxy-host.is-active {
  background: var(--active);
  color: var(--fg);
}

.p-proxy-host__dot {
  width: 6px;
  height: 6px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--fg-faint);
  opacity: 0.6;
}

.p-proxy-host__dot.is-in {
  background: var(--ok);
  opacity: 1;
}

.p-proxy-host__name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy-head {
  display: flex;
  align-items: center;
  gap: 14px;
  height: 56px;
  flex-shrink: 0;
  padding: 0 14px 0 20px;
  border-bottom: 1px solid var(--line);
}

.p-proxy-head__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.p-proxy-head__capture {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 4px 0 12px;
  border-radius: var(--r-full);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-muted);
  transition:
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-proxy-head__capture:disabled {
  opacity: 0.6;
  cursor: default;
}

.p-proxy-head__capture.is-on {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
  color: var(--fg);
}

.p-proxy-head__dot {
  position: relative;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.is-other .p-proxy-head__dot {
  background: var(--warn);
}

.is-on .p-proxy-head__dot {
  background: var(--accent);
}

.is-on .p-proxy-head__dot::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  animation: p-proxy-ping 2.4s var(--ease-out) infinite;
}

.p-proxy-head__address {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-subtle);
}

.p-proxy-head__action {
  height: 22px;
  display: inline-flex;
  align-items: center;
  padding: 0 9px;
  border-radius: var(--r-full);
  background: rgba(255, 255, 255, 0.07);
  font-size: 11.5px;
  font-weight: 500;
  color: var(--fg);
}

.p-proxy-head__error {
  max-width: 320px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  color: var(--err);
}

.p-proxy-head__spacer {
  flex: 1;
}

@keyframes p-proxy-ping {
  0% {
    transform: scale(0.6);
    opacity: 0.7;
  }

  100% {
    transform: scale(1.7);
    opacity: 0;
  }
}
</style>
