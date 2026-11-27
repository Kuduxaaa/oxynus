<script setup lang="ts">
/**
 * Proxy view: capture state and hosts sidebar, plus the History, Intercept,
 * Repeater and Timeline sub-tabs.
 *
 * The repeater stays mounted (hidden with `v-show`) so its tabs survive
 * switching sub-tabs. Requests reach it through its exposed `open` method.
 */

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PProxyHistoryPane from '@/components/organisms/PProxyHistoryPane.vue'
import PProxyInterceptPane from '@/components/organisms/PProxyInterceptPane.vue'
import PProxyRepeaterPane from '@/components/organisms/PProxyRepeaterPane.vue'
import PProxyTimelinePane from '@/components/organisms/PProxyTimelinePane.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import type { PanelTab } from '@/components/molecules/PPanelHeader.vue'
import PRunningPulse from '@/components/atoms/PRunningPulse.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PButton from '@/components/atoms/PButton.vue'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

type ProxyTab = 'history' | 'intercept' | 'repeater' | 'timeline'

const HOSTS_COLLAPSED = 5

const CONFIRM_MS = 4000

const proxy = useProxyStore()

const ui = useUiStore()

const vaults = useVaultsStore()

const tab = ref<ProxyTab>('history')

const scope = ref<'all' | 'in-scope'>('all')

const hostFilter = ref<string | null>(null)

const hostsExpanded = ref<boolean>(false)

const toggling = ref<boolean>(false)

const confirmingClear = ref<boolean>(false)

const clearing = ref<boolean>(false)

const repeater = ref<InstanceType<typeof PProxyRepeaterPane> | null>(null)

let confirmTimer: number | undefined

const address = computed<string>(() => (proxy.status ? `${proxy.status.host}:${proxy.status.port}` : ''))

const runningElsewhere = computed<boolean>(() => Boolean(proxy.status?.running && !proxy.capturingHere))

/**
 * Plain-language capture state for the subtitle and the sidebar row.
 */
const stateLabel = computed<string>(() => {
  if (!proxy.status) {
    return 'checking proxy'
  }

  if (proxy.capturingHere) {
    return `listening · ${address.value}`
  }

  if (runningElsewhere.value) {
    return `capturing into another vault · ${address.value}`
  }

  return 'stopped'
})

const toggleLabel = computed<string>(() => {
  if (proxy.capturingHere) {
    return 'Stop capture'
  }

  return runningElsewhere.value ? 'Capture here' : 'Start capture'
})

const sortedHosts = computed(() => [...proxy.hosts].sort((a, b) => b.count - a.count))

const visibleHosts = computed(() =>
  hostsExpanded.value ? sortedHosts.value : sortedHosts.value.slice(0, HOSTS_COLLAPSED),
)

const totalCount = computed<number>(() => proxy.hosts.reduce((sum, host) => sum + host.count, 0))

const inScopeCount = computed<number>(() =>
  proxy.hosts.filter((host) => host.in_scope).reduce((sum, host) => sum + host.count, 0),
)

const scopes = computed(() => [
  { id: 'all' as const, label: 'All hosts', count: totalCount.value },
  { id: 'in-scope' as const, label: 'In-scope only', count: inScopeCount.value },
])

const tabs = computed<PanelTab[]>(() => [
  { id: 'history', label: 'History', count: proxy.items.length },
  { id: 'intercept', label: 'Intercept' },
  { id: 'repeater', label: 'Repeater', count: repeater.value?.count ?? 0 },
  { id: 'timeline', label: 'Timeline' },
])

const footer = computed<string>(() => {
  if (!proxy.status) {
    return 'proxy status unknown'
  }

  return proxy.status.running ? `proxy on ${address.value}` : `proxy stopped · ${address.value}`
})

onMounted(() => {
  proxy.loadStatus().catch(ui.fail)
})

onBeforeUnmount(() => window.clearTimeout(confirmTimer))

/**
 * Start, stop, or move capture to the active vault.
 */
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

function reload(): void {
  if (proxy.loading) {
    return
  }

  proxy.load().catch(ui.fail)
  proxy.loadStatus().catch(ui.fail)
}

function toggleHost(host: string): void {
  hostFilter.value = hostFilter.value === host ? null : host
  tab.value = 'history'
}

/**
 * Download the proxy CA certificate so HTTPS traffic can be inspected.
 */
function downloadCa(): void {
  if (!proxy.status?.ca_cert_url) {
    return
  }

  const link = document.createElement('a')

  link.href = proxy.status.ca_cert_url
  link.download = ''
  document.body.appendChild(link)
  link.click()
  link.remove()
}

/**
 * Load the selected flow into the repeater, optionally sending it at once.
 */
function repeat(send: boolean): void {
  if (!proxy.detail || !repeater.value) {
    return
  }

  repeater.value.open(proxy.detail, send)
  tab.value = 'repeater'
}
</script>

<template>
  <PSecondaryNav title="Capture" :footer="footer">
    <template #action>
      <PIconButton tooltip="Reload history" @click="reload">
        <PIcon name="refresh" :size="12" />
      </PIconButton>
    </template>

    <PNavRow active label="Live capture" :sub="`${proxy.items.length} reqs · ${stateLabel}`">
      <template #leading><PRunningPulse :paused="proxy.paused" /></template>
    </PNavRow>

    <PNavRow
      v-if="proxy.status?.ca_cert_url"
      label="CA certificate"
      sub="Install it to inspect HTTPS"
      @click="downloadCa"
    >
      <template #leading><PIcon name="lock" :size="12" /></template>
      <template #trailing><PIcon name="external" :size="11" /></template>
    </PNavRow>

    <div v-if="proxy.status?.error" class="p-proxy__status-error">{{ proxy.status.error }}</div>

    <div class="p-proxy__group">
      <div class="label p-proxy__group-label">Scope</div>

      <button
        v-for="s in scopes"
        :key="s.id"
        type="button"
        class="p-proxy__scope-btn"
        :class="{ 'is-active': scope === s.id }"
        @click="scope = s.id"
      >
        <span>{{ s.label }}</span>
        <span class="tabular p-proxy__scope-count">{{ s.count }}</span>
      </button>
    </div>

    <div v-if="sortedHosts.length" class="p-proxy__group">
      <div class="label p-proxy__group-label">Hosts</div>

      <button
        v-for="h in visibleHosts"
        :key="h.host"
        type="button"
        class="p-proxy__host"
        :class="{ 'is-active': hostFilter === h.host, 'is-out': !h.in_scope }"
        :title="h.in_scope ? h.host : `${h.host} · out of scope`"
        @click="toggleHost(h.host)"
      >
        <span class="p-proxy__host-name">{{ h.host }}</span>
        <span class="tabular p-proxy__host-count">{{ h.count }}</span>
      </button>

      <button
        v-if="sortedHosts.length > HOSTS_COLLAPSED"
        type="button"
        class="p-proxy__host-more"
        @click="hostsExpanded = !hostsExpanded"
      >
        {{ hostsExpanded ? 'Show less' : `Show ${sortedHosts.length - HOSTS_COLLAPSED} more` }}
      </button>
    </div>
  </PSecondaryNav>

  <PMainPanel>
    <PPanelHeader
      :breadcrumb="[{ label: 'Proxy' }, { label: vaults.active?.name ?? 'No vault' }]"
      title="HTTP / HTTPS proxy"
      :tabs="tabs"
      :active-tab="tab"
      @tab="(id: string) => (tab = id as ProxyTab)"
    >
      <template #subtitle>
        <span class="p-proxy__subtitle">
          <PRunningPulse :paused="proxy.paused" />
          <span>{{ stateLabel }}</span>
          <span class="p-proxy__sep">·</span>
          <span class="tabular">{{ proxy.items.length }} reqs</span>
          <span class="p-proxy__sep">·</span>
          <span class="tabular p-proxy__err">{{ proxy.errors }} err</span>
        </span>
      </template>

      <template #actions>
        <PButton variant="ghost" :disabled="toggling || !vaults.active" @click="toggleCapture">
          <template #icon>
            <PIcon :name="proxy.capturingHere ? 'pause' : 'play'" :size="12" />
          </template>
          {{ toggleLabel }}
        </PButton>

        <template v-if="confirmingClear">
          <PButton variant="ghost" :disabled="clearing" @click="confirmingClear = false">Cancel</PButton>
          <PButton variant="accent" :disabled="clearing" @click="clearHistory">Clear all history</PButton>
        </template>

        <PButton v-else variant="ghost" :disabled="!proxy.items.length" @click="armClear">
          <template #icon><PIcon name="refresh" :size="12" /></template>
          Clear
        </PButton>
      </template>
    </PPanelHeader>

    <PProxyHistoryPane
      v-if="tab === 'history'"
      v-model:host="hostFilter"
      :in-scope-only="scope === 'in-scope'"
      @repeat="repeat"
    />

    <PProxyInterceptPane v-else-if="tab === 'intercept'" />

    <PProxyTimelinePane v-else-if="tab === 'timeline'" />

    <PProxyRepeaterPane v-show="tab === 'repeater'" ref="repeater" />
  </PMainPanel>
</template>

<style scoped>
.p-proxy__group {
  margin-top: 14px;
  padding: 0 4px;
}

.p-proxy__group-label {
  padding: 0 6px 6px;
}

.p-proxy__status-error {
  margin: 8px 8px 0;
  font-size: 11px;
  line-height: 1.5;
  color: var(--err);
}

.p-proxy__scope-btn {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 5px 8px;
  border-radius: var(--r-2);
  background: transparent;
  color: var(--fg);
  font-size: var(--t-sm);
  text-align: left;
}

.p-proxy__scope-btn:hover {
  background: var(--hover);
}

.p-proxy__scope-btn.is-active {
  background: var(--active);
}

.p-proxy__scope-count {
  font-size: 11px;
  color: var(--fg-subtle);
}

.p-proxy__host {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 4px 8px;
  font-size: 11px;
  text-align: left;
  background: transparent;
  border-radius: var(--r-2);
}

.p-proxy__host:hover {
  background: var(--hover);
}

.p-proxy__host.is-active {
  background: var(--active);
}

.p-proxy__host.is-out {
  opacity: 0.55;
}

.p-proxy__host-name {
  font-family: var(--font-mono);
  color: var(--fg-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy__host.is-active .p-proxy__host-name {
  color: var(--fg);
}

.p-proxy__host-count {
  color: var(--fg-subtle);
}

.p-proxy__host-more {
  margin-top: 6px;
  width: 100%;
  padding: 5px 8px;
  font-size: 11px;
  color: var(--fg-subtle);
  text-align: left;
  border-radius: var(--r-2);
  transition: color var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease);
}

.p-proxy__host-more:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-proxy__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.p-proxy__sep {
  color: var(--fg-faint);
}

.p-proxy__err {
  color: var(--err);
}
</style>
