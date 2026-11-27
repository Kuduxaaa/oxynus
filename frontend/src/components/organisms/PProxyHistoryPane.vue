<script setup lang="ts">
/**
 * HTTP history: one compact toolbar (search, method and status filters,
 * column layout), the virtualized table and the resizable request panel.
 *
 * The scope view and host filter come from the proxy sidebar; search,
 * method and status are local to this pane. Filters apply to the loaded
 * history; scrolling near the end loads older pages from the backend.
 */

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PIconButton from '../atoms/PIconButton.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import PFlowTable from './PFlowTable.vue'
import PProxyDetail from './PProxyDetail.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { FLOW_COLUMNS, useFlowTablePrefs, type FlowColumn } from '@/composables/useFlowTablePrefs'
import { useFlowActions } from '@/composables/useFlowActions'
import { useResizable } from '@/composables/useResizable'
import { useComparerStore } from '@/stores/comparer'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import type { HttpMethod, ProxyEntry } from '@/types'

type StatusClass = '2' | '3' | '4' | '5' | 'error'

interface Props {
  host?:        string | null
  inScopeOnly?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  host:        null,
  inScopeOnly: false,
})

const emit = defineEmits<{
  'update:host': [value: string | null]
  repeat:        [send: boolean]
  compared:      [full: boolean]
}>()

const METHODS: HttpMethod[] = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD']

const STATUSES: { id: StatusClass; label: string }[] = [
  { id: '2',     label: '2xx Success' },
  { id: '3',     label: '3xx Redirect' },
  { id: '4',     label: '4xx Client error' },
  { id: '5',     label: '5xx Server error' },
  { id: 'error', label: 'Failed requests' },
]

const COLUMN_LABELS: Record<FlowColumn, string> = {
  id:       '#',
  method:   'Method',
  host:     'Host',
  path:     'Path',
  status:   'Status',
  mime:     'Type',
  size:     'Size',
  duration: 'Time',
  source:   'Source',
  time:     'Captured at',
}

const proxy = useProxyStore()
const ui = useUiStore()
const prefs = useFlowTablePrefs()
const actions = useFlowActions()
const comparer = useComparerStore()

const detailPanel = useResizable('proxy-detail', { initial: 520, min: 360, max: 960 })

const search = ref<string>('')
const searchInput = ref<HTMLInputElement | null>(null)
const methods = ref<Set<string>>(new Set())
const statuses = ref<Set<StatusClass>>(new Set())

const filtered = computed<ProxyEntry[]>(() => {
  const needle = search.value.trim().toLowerCase()

  return proxy.items.filter((row) => {
    if (props.inScopeOnly && !row.in_scope) return false
    if (props.host && row.host !== props.host) return false
    if (methods.value.size && !methods.value.has(row.method)) return false

    if (statuses.value.size) {
      const status: StatusClass = row.error ? 'error' : (String(row.status)[0] as StatusClass)

      if (!statuses.value.has(status)) return false
    }

    return !needle || `${row.host}${row.path} ${row.status} ${row.mime}`.toLowerCase().includes(needle)
  })
})

const activeFilters = computed<number>(() => methods.value.size + statuses.value.size + (props.host ? 1 : 0) + (search.value ? 1 : 0))

const setupHint = computed<string>(() => {
  const status = proxy.status
  const address = status ? `${status.host}:${status.port}` : 'the proxy address'
  const start = proxy.capturingHere ? '' : 'Start capture for this vault, then s'

  return `${start || 'S'}et your browser's HTTP and HTTPS proxy to ${address}. To read HTTPS, install the proxy CA certificate from Proxy settings.`
})

function toggle<T>(set: Set<T>, value: T): Set<T> {
  const next = new Set(set)

  if (next.has(value)) {
    next.delete(value)
  } else {
    next.add(value)
  }

  return next
}

function clearFilters(): void {
  search.value = ''
  methods.value = new Set()
  statuses.value = new Set()
  emit('update:host', null)
}

function select(row: ProxyEntry): void {
  proxy.select(row.id).catch(ui.fail)
}

/**
 * Load the row's full exchange, then hand it to the repeater.
 */
async function repeat(row: ProxyEntry, send: boolean): Promise<void> {
  try {
    await proxy.select(row.id)
    emit('repeat', send)
  } catch (error) {
    ui.fail(error)
  }
}

/**
 * Put the row into the next comparer slot; once both slots are filled,
 * switch to the comparer.
 */
async function compare(row: ProxyEntry): Promise<void> {
  try {
    const side = comparer.place(await actions.load(row))

    ui.notify(side === 'left' ? 'Added as A — pick a second request to compare' : 'Added as B')
    emit('compared', side === 'right')
  } catch (error) {
    ui.fail(error)
  }
}

function loadOlder(): void {
  if (proxy.loading || proxy.exhausted) {
    return
  }

  proxy.loadOlder().catch(ui.fail)
}

/**
 * "/" focuses the search field from anywhere on the page.
 */
function onKeydown(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null
  const typing = target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))

  if (event.key === '/' && !typing) {
    event.preventDefault()
    searchInput.value?.focus()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div v-if="!proxy.items.length" class="p-history__empty">
    <div v-if="proxy.loading" class="p-history__loading">
      <div v-for="line in 10" :key="line" class="p-history__bone-row">
        <span class="phantom-skeleton" style="width: 48px" />
        <span class="phantom-skeleton" style="width: 56px" />
        <span class="phantom-skeleton" :style="{ width: `${140 + ((line * 37) % 90)}px` }" />
        <span class="phantom-skeleton" :style="{ width: `${220 + ((line * 53) % 200)}px` }" />
      </div>
    </div>

    <PEmptyTorii v-else title="No traffic yet" :hint="setupHint" />
  </div>

  <div v-else class="p-history">
    <div class="p-history__toolbar">
      <label class="p-history__search">
        <PIcon name="search" :size="14" />
        <input ref="searchInput" v-model="search" type="search" placeholder="Search host, path, status, type" @keydown.esc="search = ''" />
        <kbd v-if="!search">/</kbd>
      </label>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-history__filter" :class="{ 'is-set': methods.size }">
            Method <b>{{ methods.size ? [...methods].join(', ') : 'All' }}</b>
            <PIcon name="chevron-down" :size="12" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="start" class="w-44">
          <DropdownMenuCheckboxItem
            v-for="method in METHODS"
            :key="method"
            :model-value="methods.has(method)"
            @select.prevent="methods = toggle(methods, method)"
          >
            <span class="tok-method font-mono text-xs" :class="`tok-method-${method.toLowerCase()}`">{{ method }}</span>
          </DropdownMenuCheckboxItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-history__filter" :class="{ 'is-set': statuses.size }">
            Status <b>{{ statuses.size ? `${statuses.size} selected` : 'All' }}</b>
            <PIcon name="chevron-down" :size="12" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="start" class="w-52">
          <DropdownMenuCheckboxItem
            v-for="status in STATUSES"
            :key="status.id"
            :model-value="statuses.has(status.id)"
            @select.prevent="statuses = toggle(statuses, status.id)"
          >
            {{ status.label }}
          </DropdownMenuCheckboxItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <button v-if="host" type="button" class="p-history__chip" @click="emit('update:host', null)">
        {{ host }}
        <PIcon name="close" :size="11" />
      </button>

      <button v-if="activeFilters" type="button" class="p-history__clear" @click="clearFilters">Clear</button>

      <span class="p-history__spacer" />

      <span class="p-history__count">
        <b>{{ filtered.length.toLocaleString() }}</b>
        <template v-if="filtered.length !== proxy.items.length"> of {{ proxy.items.length.toLocaleString() }}</template>
        {{ filtered.length === 1 ? 'request' : 'requests' }}
      </span>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <PIconButton tooltip="Table settings" tooltip-position="bottom">
            <PIcon name="layers" :size="15" />
          </PIconButton>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="end" class="w-56">
          <DropdownMenuLabel class="p-history__menu-label">Columns</DropdownMenuLabel>

          <DropdownMenuCheckboxItem
            v-for="column in FLOW_COLUMNS"
            :key="column"
            :model-value="prefs.visibility.value[column] !== false"
            :disabled="column === 'path'"
            @select.prevent="prefs.visibility.value = { ...prefs.visibility.value, [column]: prefs.visibility.value[column] === false }"
          >
            {{ COLUMN_LABELS[column] }}
          </DropdownMenuCheckboxItem>

          <DropdownMenuSeparator class="bg-hair" />

          <DropdownMenuCheckboxItem
            :model-value="prefs.highlightScope.value"
            @select.prevent="prefs.highlightScope.value = !prefs.highlightScope.value"
          >
            Highlight in-scope requests
          </DropdownMenuCheckboxItem>

          <DropdownMenuItem @select="prefs.resetLayout()">Reset layout</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>

    <div class="p-history__body">
      <div v-if="!filtered.length" class="p-history__none">
        No requests match these filters.
        <button type="button" @click="clearFilters">Clear filters</button>
      </div>

      <PFlowTable
        v-else
        :rows="filtered"
        :selected-id="proxy.selectedId"
        @select="select"
        @repeat="repeat"
        @filter-host="(value: string) => emit('update:host', value)"
        @compare="compare"
        @near-end="loadOlder"
      />

      <Transition name="p-history__detail">
        <aside
          v-if="proxy.selected"
          class="p-history__detail"
          :class="{ 'is-dragging': detailPanel.dragging.value }"
          :style="{ width: `${detailPanel.width.value}px` }"
        >
          <PResizeHandle :panel="detailPanel" edge="start" label="Resize request panel" />

          <button type="button" class="p-history__close" aria-label="Close request panel" @click="proxy.clearSelection()">
            <PIcon name="close" :size="14" />
          </button>

          <PProxyDetail :request="proxy.selected" @repeat="(send: boolean) => emit('repeat', send)" />
        </aside>
      </Transition>
    </div>
  </div>
</template>

<style scoped>
.p-history {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-history__toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 52px;
  flex-shrink: 0;
  padding: 0 12px 0 16px;
  border-bottom: 1px solid var(--line);
}

.p-history__search {
  display: flex;
  align-items: center;
  gap: 8px;
  width: min(380px, 34vw);
  height: 34px;
  padding: 0 8px 0 12px;
  margin-right: 6px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-faint);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-history__search:focus-within {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-history__search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--fg);
}

.p-history__search input::placeholder {
  color: var(--fg-faint);
}

.p-history__search input::-webkit-search-cancel-button {
  display: none;
}

.p-history__search kbd {
  font-family: var(--font-sans);
  font-size: 11px;
  padding: 0 6px;
  border-radius: 5px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--fg-subtle);
}

.p-history__filter {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 10px 0 12px;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-subtle);
  white-space: nowrap;
  transition:
    box-shadow var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-history__filter:hover,
.p-history__filter[data-state='open'] {
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg-muted);
}

.p-history__filter b {
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
  color: var(--fg);
}

.p-history__filter.is-set {
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-history__filter svg {
  color: var(--fg-faint);
}

.p-history__chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 8px 0 10px;
  border-radius: var(--r-full);
  background: var(--accent-soft);
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-history__clear {
  height: 28px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-history__clear:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-history__spacer {
  flex: 1;
}

.p-history__count {
  font-size: 12.5px;
  color: var(--fg-faint);
  white-space: nowrap;
  margin-right: 4px;
}

.p-history__count b {
  font-weight: 500;
  color: var(--fg-muted);
  font-variant-numeric: tabular-nums;
}

.p-history__menu-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-history__body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.p-history__none {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 13px;
  color: var(--fg-subtle);
}

.p-history__none button {
  font-size: 12.5px;
  color: var(--accent);
}

.p-history__detail {
  position: relative;
  flex-shrink: 0;
  display: flex;
  min-height: 0;
  border-left: 1px solid var(--line);
  transition: width 320ms var(--ease-out);
}

.p-history__detail.is-dragging {
  transition: none;
}

.p-history__close {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
}

.p-history__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-history__detail-enter-active {
  transition:
    opacity 220ms var(--ease-out),
    transform 280ms var(--ease-out);
}

.p-history__detail-leave-active {
  transition:
    opacity 140ms var(--ease),
    transform 140ms var(--ease);
}

.p-history__detail-enter-from,
.p-history__detail-leave-to {
  opacity: 0;
  transform: translateX(16px);
}

.p-history__empty {
  flex: 1;
  display: flex;
  min-height: 0;
}

.p-history__empty > :only-child {
  flex: 1;
}

.p-history__loading {
  display: grid;
  align-content: start;
  gap: 14px;
  padding: 18px 24px;
}

.p-history__bone-row {
  display: flex;
  gap: 18px;
}

.p-history__bone-row span {
  height: 12px;
  border-radius: 4px;
}
</style>
