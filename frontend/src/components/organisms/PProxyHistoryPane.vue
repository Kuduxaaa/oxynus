<script setup lang="ts">
/**
 * Proxy "History" sub-pane: filter bar, captured traffic with a waterfall,
 * and a closable detail pane.
 *
 * Scope and host filters come from the proxy sidebar; search, method and
 * status filters are local. All filtering is applied to the loaded page of
 * history only; "Load older" fetches the next page.
 */

import { computed, ref } from 'vue'
import PSearchInput from '../atoms/PSearchInput.vue'
import PIcon from '../atoms/PIcon.vue'
import PIconButton from '../atoms/PIconButton.vue'
import PFilterChip from '../atoms/PFilterChip.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import PButton from '../atoms/PButton.vue'
import PMethodChip from '../molecules/PMethodChip.vue'
import PProxyDetail from './PProxyDetail.vue'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { formatBytes, methodColor, statusColor } from '@/utils/format'
import type { HttpMethod, ProxyEntry } from '@/types'

type StatusClass = 'all' | '2xx' | '3xx' | '4xx' | '5xx'

interface Props {
  host?: string | null
  inScopeOnly?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  host: null,
  inScopeOnly: false,
})

const emit = defineEmits<{
  'update:host': [value: string | null]
  repeat: [send: boolean]
}>()

const proxy = useProxyStore()

const ui = useUiStore()

const filter = ref<string>('')

const methodFilter = ref<Set<HttpMethod>>(new Set())

const statusFilter = ref<StatusClass>('all')

const advancedOpen = ref<boolean>(false)

const METHODS: HttpMethod[] = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']

const STATUS_CLASSES: StatusClass[] = ['all', '2xx', '3xx', '4xx', '5xx']

const filtered = computed<ProxyEntry[]>(() => {
  const needle = filter.value.trim().toLowerCase()

  return proxy.items.filter((row) => {
    if (props.inScopeOnly && !row.in_scope) {
      return false
    }

    if (props.host && row.host !== props.host) {
      return false
    }

    if (needle && !`${row.host}${row.path}`.toLowerCase().includes(needle)) {
      return false
    }

    if (methodFilter.value.size && !methodFilter.value.has(row.method)) {
      return false
    }

    if (statusFilter.value !== 'all') {
      return Math.floor(row.status / 100) === Number(statusFilter.value[0])
    }

    return true
  })
})

/**
 * Time window of the visible rows, used to place waterfall marks.
 */
const timeWindow = computed(() => {
  if (!filtered.value.length) {
    return { start: 0, span: 1, maxDur: 1 }
  }

  let start = Infinity
  let end = -Infinity
  let maxDur = 1

  for (const row of filtered.value) {
    start = Math.min(start, row.ts)
    end = Math.max(end, row.ts + row.dur)
    maxDur = Math.max(maxDur, row.dur)
  }

  return { start, span: Math.max(end - start, 1), maxDur }
})

const activeFilterCount = computed<number>(
  () => (methodFilter.value.size ? 1 : 0) + (statusFilter.value !== 'all' ? 1 : 0),
)

const loadingOlder = ref<boolean>(false)

/**
 * Setup guidance shown while the vault has no captured traffic.
 */
const setupHint = computed<string>(() => {
  const status = proxy.status
  const start = proxy.capturingHere ? '' : 'Start capture for this vault, then s'
  const point = status
    ? `${start || 'S'}et your browser's HTTP and HTTPS proxy to ${status.host}:${status.port}.`
    : `${start || 'S'}et your browser's HTTP and HTTPS proxy to the proxy address.`

  return `${point} To read HTTPS traffic, install the proxy CA certificate in your browser or system trust store.`
})

function toggleMethod(m: HttpMethod): void {
  const next = new Set(methodFilter.value)

  if (next.has(m)) {
    next.delete(m)
  } else {
    next.add(m)
  }

  methodFilter.value = next
}

function clearFilters(): void {
  filter.value = ''
  methodFilter.value = new Set()
  statusFilter.value = 'all'
  emit('update:host', null)
}

function rowStartPct(row: ProxyEntry): number {
  return ((row.ts - timeWindow.value.start) / timeWindow.value.span) * 80
}

function rowWidthPct(row: ProxyEntry): number {
  return Math.min(Math.max(2, (row.dur / timeWindow.value.maxDur) * 20), 100 - rowStartPct(row))
}

function statusLabel(row: ProxyEntry): string {
  if (row.error) {
    return 'Failed'
  }

  return row.status ? String(row.status) : '—'
}

function rowColor(row: ProxyEntry): string {
  if (row.error) {
    return 'var(--err)'
  }

  return row.status ? statusColor(row.status) : 'var(--fg-faint)'
}

async function loadOlder(): Promise<void> {
  loadingOlder.value = true

  try {
    await proxy.loadOlder()
  } catch (error) {
    ui.fail(error)
  } finally {
    loadingOlder.value = false
  }
}

function select(row: ProxyEntry): void {
  proxy.select(row.id).catch(ui.fail)
}

function closeDetail(): void {
  proxy.clearSelection()
}
</script>

<template>
  <div v-if="!proxy.items.length" class="p-proxy-history__empty">
    <PEmptyTorii
      v-if="proxy.loading"
      title="Loading history"
    />

    <PEmptyTorii
      v-else
      title="No traffic yet"
      :hint="setupHint"
    >
      <template v-if="proxy.status?.ca_cert_url" #action>
        <a class="p-proxy-history__ca" :href="proxy.status.ca_cert_url" download>
          <PIcon name="lock" :size="11" />
          Download CA certificate
        </a>
      </template>
    </PEmptyTorii>
  </div>

  <template v-else>
    <div class="p-proxy-history__bar">
      <PSearchInput v-model="filter" placeholder="Filter by host or path…" />

      <button
        type="button"
        class="p-proxy-history__filter-btn"
        :class="{ 'is-active': advancedOpen || activeFilterCount > 0 }"
        @click="advancedOpen = !advancedOpen"
      >
        <PIcon name="filter" :size="11" />
        Filters
        <span v-if="activeFilterCount > 0" class="p-proxy-history__filter-badge">{{ activeFilterCount }}</span>
      </button>

      <PFilterChip v-if="host" variant="flat" active @click="emit('update:host', null)">
        {{ host }}
        <PIcon name="close" :size="9" />
      </PFilterChip>

      <button
        v-if="filter || activeFilterCount > 0 || host"
        type="button"
        class="p-proxy-history__clear"
        @click="clearFilters"
      >Clear</button>

      <span class="p-proxy-history__spacer" />

      <span class="p-proxy-history__count">
        <span class="tabular">{{ filtered.length }}</span>
        <span class="p-proxy-history__count-of">of {{ proxy.items.length }} loaded</span>
      </span>
    </div>

    <Transition name="p-proxy-history__advanced">
      <div v-if="advancedOpen" class="p-proxy-history__advanced">
        <div class="p-proxy-history__group">
          <span class="label">Method</span>
          <div class="p-proxy-history__chips">
            <PMethodChip
              v-for="m in METHODS"
              :key="m"
              :method="m"
              variant="chip"
              :active="methodFilter.has(m)"
              @click="toggleMethod(m)"
            />
          </div>
        </div>

        <div class="p-proxy-history__group">
          <span class="label">Status</span>
          <div class="p-proxy-history__chips">
            <PFilterChip
              v-for="s in STATUS_CLASSES"
              :key="s"
              variant="flat"
              :active="statusFilter === s"
              @click="statusFilter = s"
            >{{ s }}</PFilterChip>
          </div>
        </div>
      </div>
    </Transition>

    <div class="p-proxy-history__split">
      <div class="p-proxy-history__list">
        <div class="p-proxy-history__head">
          <span class="p-proxy-history__h-method">Method</span>
          <span class="p-proxy-history__h-host">Host</span>
          <span>Path</span>
          <span class="p-proxy-history__h-right p-proxy-history__h-status">Status</span>
          <span class="p-proxy-history__h-right p-proxy-history__h-size">Size</span>
          <span class="p-proxy-history__h-right p-proxy-history__h-time">Time</span>
          <span class="p-proxy-history__h-waterfall">Waterfall</span>
        </div>

        <button
          v-for="row in filtered"
          :key="row.id"
          type="button"
          class="p-proxy-history__row"
          :class="{ 'is-selected': proxy.selectedId === row.id, 'is-muted': !row.in_scope }"
          :title="row.error ?? (row.in_scope ? undefined : 'Out of scope')"
          @click="select(row)"
        >
          <span v-if="row.source === 'replay'" class="p-proxy-history__rail" />

          <span class="p-proxy-history__cell p-proxy-history__method" :style="{ color: methodColor(row.method) }">
            {{ row.method }}
          </span>

          <span class="p-proxy-history__cell p-proxy-history__host">
            <PIcon v-if="row.is_https" name="lock" :size="9" class="p-proxy-history__lock" />
            <span class="p-proxy-history__truncate">{{ row.host }}</span>
          </span>

          <span class="p-proxy-history__cell p-proxy-history__path">
            <span v-if="row.source === 'replay'" class="p-proxy-history__tag">replay</span>{{ row.path }}
          </span>

          <span class="p-proxy-history__cell p-proxy-history__h-right" :style="{ color: rowColor(row) }">
            {{ statusLabel(row) }}
          </span>

          <span class="p-proxy-history__cell p-proxy-history__h-right p-proxy-history__sub">
            {{ formatBytes(row.size) }}
          </span>

          <span class="p-proxy-history__cell p-proxy-history__h-right p-proxy-history__sub">
            {{ row.dur }}ms
          </span>

          <span class="p-proxy-history__cell p-proxy-history__waterfall">
            <span
              class="p-proxy-history__bar-mark"
              :style="{
                left: `${rowStartPct(row)}%`,
                width: `${rowWidthPct(row)}%`,
                background: rowColor(row),
              }"
            />
          </span>
        </button>

        <div v-if="!filtered.length" class="p-proxy-history__none">No loaded requests match these filters.</div>

        <div v-if="!proxy.exhausted" class="p-proxy-history__older">
          <PButton variant="ghost" :disabled="loadingOlder || proxy.loading" @click="loadOlder">
            {{ loadingOlder ? 'Loading…' : 'Load older' }}
          </PButton>
        </div>
      </div>

      <Transition name="p-proxy-history__detail">
        <aside v-if="proxy.selected" class="p-proxy-history__detail">
          <div class="p-proxy-history__detail-close">
            <PIconButton tooltip="Close detail" tooltip-position="left" @click="closeDetail">
              <PIcon name="close" :size="12" />
            </PIconButton>
          </div>

          <PProxyDetail :request="proxy.selected" @repeat="(send: boolean) => emit('repeat', send)" />
        </aside>
      </Transition>
    </div>
  </template>
</template>

<style scoped>
.p-proxy-history__bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--bg-elev);
  flex-shrink: 0;
}

.p-proxy-history__filter-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 26px;
  padding: 0 10px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg-muted);
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--r-2);
  transition:
    background var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease),
    border-color var(--dur-fast) var(--ease);
}

.p-proxy-history__filter-btn:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-proxy-history__filter-btn.is-active {
  color: var(--accent);
  background: var(--accent-soft);
}

.p-proxy-history__filter-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 16px;
  height: 16px;
  padding: 0 5px;
  border-radius: var(--r-full);
  background: var(--accent);
  color: var(--accent-text);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
  line-height: 1;
}

.p-proxy-history__clear {
  height: 26px;
  padding: 0 8px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg-subtle);
  border-radius: var(--r-2);
  transition: color var(--dur-fast) var(--ease);
}

.p-proxy-history__clear:hover {
  color: var(--fg);
}

.p-proxy-history__spacer {
  flex: 1;
}

.p-proxy-history__count {
  display: inline-flex;
  gap: 4px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-muted);
}

.p-proxy-history__count-of {
  color: var(--fg-faint);
}

.p-proxy-history__advanced {
  display: flex;
  gap: 18px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
  flex-shrink: 0;
}

.p-proxy-history__group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-proxy-history__chips {
  display: flex;
  gap: 4px;
}

.p-proxy-history__advanced-enter-active,
.p-proxy-history__advanced-leave-active {
  transition:
    opacity var(--dur-fast) var(--ease),
    max-height var(--dur) var(--ease-out);
  overflow: hidden;
  max-height: 60px;
}

.p-proxy-history__advanced-enter-from,
.p-proxy-history__advanced-leave-to {
  opacity: 0;
  max-height: 0;
  padding-top: 0;
  padding-bottom: 0;
}

.p-proxy-history__split {
  flex: 1;
  display: flex;
  min-height: 0;
}

.p-proxy-history__list {
  flex: 1;
  overflow: auto;
  min-width: 0;
}

.p-proxy-history__head,
.p-proxy-history__row {
  display: grid;
  grid-template-columns: 64px 140px minmax(0, 1fr) 60px 64px 64px 180px;
  gap: 12px;
  align-items: center;
  padding: 6px 16px;
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.p-proxy-history__head {
  padding: 9px 16px;
  position: sticky;
  top: 0;
  background: var(--bg);
  z-index: 1;
  border-bottom: 1px solid var(--line);
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
  color: var(--fg-subtle);
  font-weight: 500;
  font-family: var(--font-sans);
}

.p-proxy-history__h-right {
  text-align: right;
}

.p-proxy-history__h-method {
  /* keeps header alignment with the row's method cell */
}

.p-proxy-history__row {
  width: 100%;
  text-align: left;
  background: transparent;
  cursor: pointer;
  position: relative;
  border-bottom: 1px solid var(--line-soft);
  transition: background var(--dur-fast) var(--ease);
}

.p-proxy-history__row:hover {
  background: var(--hover);
}

.p-proxy-history__row.is-selected {
  background: var(--selected);
}

.p-proxy-history__rail {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--accent);
}

.p-proxy-history__cell {
  min-width: 0;
}

.p-proxy-history__method {
  font-weight: 600;
}

.p-proxy-history__host {
  color: var(--fg-muted);
  display: inline-flex;
  align-items: center;
  gap: 4px;
  overflow: hidden;
}

.p-proxy-history__lock {
  color: var(--fg-faint);
  flex-shrink: 0;
}

.p-proxy-history__truncate {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy-history__path {
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy-history__sub {
  color: var(--fg-subtle);
  font-variant-numeric: tabular-nums;
}

.p-proxy-history__waterfall {
  position: relative;
  height: 14px;
}

.p-proxy-history__bar-mark {
  position: absolute;
  top: 5px;
  height: 4px;
  opacity: 0.7;
  border-radius: 999px;
}

.p-proxy-history__detail {
  position: relative;
  width: 460px;
  flex-shrink: 0;
  border-left: 1px solid var(--line);
  background: var(--bg-elev);
  display: flex;
}

.p-proxy-history__detail-close {
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 2;
}

.p-proxy-history__detail-enter-active,
.p-proxy-history__detail-leave-active {
  transition:
    width var(--dur) var(--ease-out),
    opacity var(--dur) var(--ease-out);
}

.p-proxy-history__detail-enter-from,
.p-proxy-history__detail-leave-to {
  width: 0;
  opacity: 0;
}

.p-proxy-history__empty {
  flex: 1;
  display: flex;
  padding: 40px;
}

.p-proxy-history__ca {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 26px;
  padding: 0 10px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg);
  border: 1px solid var(--line-strong);
  border-radius: var(--r-2);
  text-decoration: none;
  transition: background var(--dur-fast) var(--ease);
}

.p-proxy-history__ca:hover {
  background: var(--hover);
}

.p-proxy-history__row.is-muted {
  opacity: 0.5;
}

.p-proxy-history__row.is-muted.is-selected {
  opacity: 0.8;
}

.p-proxy-history__tag {
  margin-right: 6px;
  padding: 0 4px;
  font-size: 9.5px;
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
  color: var(--accent);
  border: 1px solid var(--accent-soft);
  border-radius: var(--r-1);
}

.p-proxy-history__none {
  padding: 24px 16px;
  font-size: var(--t-sm);
  color: var(--fg-subtle);
}

.p-proxy-history__older {
  display: flex;
  justify-content: center;
  padding: 12px 16px 16px;
}
</style>
