<script setup lang="ts">
/**
 * HTTP history as a virtualized data table.
 *
 * Only the rows in view are rendered, so tens of thousands of captured
 * requests scroll smoothly. Columns sort on click, resize from their right
 * edge, reorder by dragging the header, and can be shown or hidden; the
 * layout is remembered. Arrow keys move the selection, R sends the row to
 * the repeater, and a right click opens the request's actions. Scrolling
 * near the end asks for older history (`nearEnd`).
 */

import { computed, ref, watch } from 'vue'
import {
  getCoreRowModel,
  getSortedRowModel,
  useVueTable,
  type ColumnDef,
  type Updater,
} from '@tanstack/vue-table'
import { useVirtualizer } from '@tanstack/vue-virtual'
import PIcon from '../atoms/PIcon.vue'
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuLabel,
  ContextMenuSeparator,
  ContextMenuShortcut,
  ContextMenuTrigger,
} from '@/components/ui/context-menu'
import { useFlowActions } from '@/composables/useFlowActions'
import { useFlowTablePrefs, type FlowColumn } from '@/composables/useFlowTablePrefs'
import type { ProxyEntry } from '@/types'
import { formatBytes } from '@/utils/format'
import { maskUrl } from '@/utils/secrets'

interface Props {
  rows:       ProxyEntry[]
  selectedId: number | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select:     [entry: ProxyEntry]
  repeat:     [entry: ProxyEntry, send: boolean]
  filterHost: [host: string]
  compare:    [entry: ProxyEntry]
  nearEnd:    []
}>()

const ROW_HEIGHT = 32

const COLUMN_META: Record<FlowColumn, { label: string; size: number; min: number; align?: 'end' }> = {
  id:       { label: '#',        size: 64,  min: 48 },
  method:   { label: 'Method',   size: 86,  min: 64 },
  host:     { label: 'Host',     size: 200, min: 100 },
  path:     { label: 'Path',     size: 320, min: 140 },
  status:   { label: 'Status',   size: 72,  min: 56 },
  mime:     { label: 'Type',     size: 110, min: 64 },
  size:     { label: 'Size',     size: 80,  min: 56, align: 'end' },
  duration: { label: 'Time',     size: 80,  min: 56, align: 'end' },
  source:   { label: 'Source',   size: 80,  min: 60 },
  time:     { label: 'Captured', size: 96,  min: 72 },
}

const prefs = useFlowTablePrefs()
const actions = useFlowActions()

const scroller = ref<HTMLElement | null>(null)
const menuRow = ref<ProxyEntry | null>(null)
const draggingColumn = ref<string | null>(null)

const accessors: Record<FlowColumn, (row: ProxyEntry) => string | number> = {
  id:       (row) => row.id,
  method:   (row) => row.method,
  host:     (row) => row.host,
  path:     (row) => row.path,
  status:   (row) => row.status,
  mime:     (row) => shortMime(row.mime),
  size:     (row) => row.size,
  duration: (row) => row.dur,
  source:   (row) => row.source,
  time:     (row) => row.ts,
}

const columns: ColumnDef<ProxyEntry>[] = (Object.keys(COLUMN_META) as FlowColumn[]).map((id) => ({
  id,
  accessorFn: accessors[id],
  header:     COLUMN_META[id].label,
  size:       COLUMN_META[id].size,
  minSize:    COLUMN_META[id].min,
  maxSize:    900,
}))

function apply<T>(updater: Updater<T>, current: T): T {
  return typeof updater === 'function' ? (updater as (old: T) => T)(current) : updater
}

const table = useVueTable({
  get data() {
    return props.rows
  },
  columns,
  columnResizeMode:  'onChange',
  enableSortingRemoval: false,
  getRowId:          (row) => String(row.id),
  getCoreRowModel:   getCoreRowModel(),
  getSortedRowModel: getSortedRowModel(),
  state: {
    get sorting() {
      return prefs.sorting.value
    },
    get columnOrder() {
      return prefs.order.value
    },
    get columnSizing() {
      return prefs.sizing.value
    },
    get columnVisibility() {
      return prefs.visibility.value
    },
  },
  onSortingChange:          (updater) => (prefs.sorting.value = apply(updater, prefs.sorting.value)),
  onColumnOrderChange:      (updater) => (prefs.order.value = apply(updater, prefs.order.value)),
  onColumnSizingChange:     (updater) => (prefs.sizing.value = apply(updater, prefs.sizing.value)),
  onColumnVisibilityChange: (updater) => (prefs.visibility.value = apply(updater, prefs.visibility.value)),
})

const rows = computed(() => table.getRowModel().rows)

const visibleColumns = computed(() => table.getVisibleLeafColumns())

const gridTemplate = computed<string>(() =>
  visibleColumns.value
    .map((column) => (column.id === 'path' ? `minmax(${column.getSize()}px, 1fr)` : `${column.getSize()}px`))
    .join(' '),
)

const minWidth = computed<number>(() => visibleColumns.value.reduce((sum, column) => sum + column.getSize(), 0) + 16)

const virtualizer = useVirtualizer(
  computed(() => ({
    count:            rows.value.length,
    getScrollElement: () => scroller.value,
    estimateSize:     () => ROW_HEIGHT,
    overscan:         14,
  })),
)

const virtualRows = computed(() => virtualizer.value.getVirtualItems())

const totalHeight = computed<number>(() => virtualizer.value.getTotalSize())

watch(
  () => virtualRows.value[virtualRows.value.length - 1]?.index ?? -1,
  (last) => {
    if (last >= 0 && last >= rows.value.length - 20) {
      emit('nearEnd')
    }
  },
)

watch(
  () => props.selectedId,
  (id) => {
    const index = rows.value.findIndex((row) => row.original.id === id)

    if (index >= 0) {
      virtualizer.value.scrollToIndex(index, { align: 'auto' })
    }
  },
)

function shortMime(mime: string): string {
  if (!mime) {
    return ''
  }

  const sub = mime.split('/')[1] ?? mime

  return sub.replace(/^x-/, '').replace(/\+.*$/, '')
}

function statusClass(entry: ProxyEntry): string {
  if (entry.error) {
    return 'tok-status-5'
  }

  return entry.status ? `tok-status tok-status-${String(entry.status)[0]}` : 'p-flows__faint'
}

function clock(ts: number): string {
  return new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function rowAt(event: Event): ProxyEntry | null {
  const element = (event.target as HTMLElement).closest<HTMLElement>('[data-row]')
  const id = element ? Number(element.dataset.row) : NaN

  return props.rows.find((row) => row.id === id) ?? null
}

function onContextMenu(event: MouseEvent): void {
  menuRow.value = rowAt(event)

  if (!menuRow.value) {
    event.preventDefault()
    event.stopPropagation()

    return
  }

  emit('select', menuRow.value)
}

/**
 * Arrow keys walk the sorted rows; R opens the selected one in the
 * repeater, Shift+R replays it at once.
 */
function onKeydown(event: KeyboardEvent): void {
  const index = rows.value.findIndex((row) => row.original.id === props.selectedId)

  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()

    const next = rows.value[Math.min(rows.value.length - 1, Math.max(0, index + (event.key === 'ArrowDown' ? 1 : -1)))]

    if (next) {
      emit('select', next.original)
    }

    return
  }

  const current = rows.value[index]?.original

  if (current && event.key.toLowerCase() === 'r' && !event.ctrlKey && !event.metaKey) {
    event.preventDefault()
    emit('repeat', current, event.shiftKey)
  }
}

function onHeaderDrop(target: string): void {
  const source = draggingColumn.value

  draggingColumn.value = null

  if (!source || source === target) {
    return
  }

  const order = table.getState().columnOrder.length ? [...table.getState().columnOrder] : table.getAllLeafColumns().map((column) => column.id)

  order.splice(order.indexOf(source), 1)
  order.splice(order.indexOf(target), 0, source)
  table.setColumnOrder(order)
}

defineExpose({ table, resetLayout: prefs.resetLayout })
</script>

<template>
  <div
    ref="scroller"
    class="p-flows"
    :class="{ 'is-highlighting': prefs.highlightScope.value }"
    tabindex="0"
    role="grid"
    aria-label="HTTP history"
    :aria-rowcount="rows.length"
    @keydown="onKeydown"
  >
    <div class="p-flows__head" role="row" :style="{ gridTemplateColumns: gridTemplate, minWidth: `${minWidth}px` }">
      <div
        v-for="header in table.getFlatHeaders().filter((item) => item.column.getIsVisible())"
        :key="header.id"
        class="p-flows__th"
        :class="{
          'is-end': COLUMN_META[header.id as FlowColumn].align === 'end',
          'is-sorted': header.column.getIsSorted(),
          'is-drop': draggingColumn && draggingColumn !== header.id,
        }"
        role="columnheader"
        :aria-sort="header.column.getIsSorted() === 'asc' ? 'ascending' : header.column.getIsSorted() === 'desc' ? 'descending' : 'none'"
        draggable="true"
        @dragstart="draggingColumn = header.id"
        @dragend="draggingColumn = null"
        @dragover.prevent
        @drop="onHeaderDrop(header.id)"
      >
        <button type="button" class="p-flows__sort" @click="header.column.toggleSorting()">
          {{ COLUMN_META[header.id as FlowColumn].label }}
          <PIcon
            v-if="header.column.getIsSorted()"
            name="chevron-down"
            :size="11"
            class="p-flows__arrow"
            :class="{ 'is-asc': header.column.getIsSorted() === 'asc' }"
          />
        </button>

        <span
          class="p-flows__resize"
          :class="{ 'is-resizing': header.column.getIsResizing() }"
          @mousedown.stop="header.getResizeHandler()($event)"
          @dblclick.stop="header.column.resetSize()"
          @dragstart.prevent
        />
      </div>
    </div>

    <ContextMenu :modal="false">
      <ContextMenuTrigger as-child>
        <div
          class="p-flows__body"
          :style="{ height: `${totalHeight}px`, minWidth: `${minWidth}px` }"
          @contextmenu.capture="onContextMenu"
        >
          <div
            v-for="item in virtualRows"
            :key="String(item.key)"
            class="p-flows__row"
            :class="{
              'is-selected': rows[item.index]?.original.id === selectedId,
              'is-scope': rows[item.index]?.original.in_scope,
              'is-error': rows[item.index]?.original.error,
            }"
            role="row"
            :aria-rowindex="item.index + 1"
            :aria-selected="rows[item.index]?.original.id === selectedId"
            :data-row="rows[item.index]?.original.id"
            :style="{ transform: `translateY(${item.start}px)`, gridTemplateColumns: gridTemplate }"
            @click="rows[item.index] && emit('select', rows[item.index]!.original)"
            @dblclick="rows[item.index] && emit('repeat', rows[item.index]!.original, false)"
          >
            <template v-for="column in visibleColumns" :key="column.id">
              <template v-if="rows[item.index]">
                <span v-if="column.id === 'id'" class="p-flows__td p-flows__mono p-flows__faint">{{ rows[item.index]!.original.id }}</span>
                <span v-else-if="column.id === 'method'" class="p-flows__td">
                  <span class="p-flows__method" :class="`tok-method-${rows[item.index]!.original.method.toLowerCase()}`">{{ rows[item.index]!.original.method }}</span>
                </span>
                <span v-else-if="column.id === 'host'" class="p-flows__td p-flows__host">
                  <PIcon v-if="rows[item.index]!.original.is_https" name="lock" :size="10" class="p-flows__lock" />
                  {{ rows[item.index]!.original.host }}
                </span>
                <span v-else-if="column.id === 'path'" class="p-flows__td p-flows__mono">{{ maskUrl(rows[item.index]!.original.path) }}</span>
                <span v-else-if="column.id === 'status'" class="p-flows__td p-flows__mono" :class="statusClass(rows[item.index]!.original)">
                  {{ rows[item.index]!.original.error ? 'ERR' : rows[item.index]!.original.status || '—' }}
                </span>
                <span v-else-if="column.id === 'mime'" class="p-flows__td p-flows__faint">{{ shortMime(rows[item.index]!.original.mime) }}</span>
                <span v-else-if="column.id === 'size'" class="p-flows__td p-flows__num">{{ formatBytes(rows[item.index]!.original.size) }}</span>
                <span v-else-if="column.id === 'duration'" class="p-flows__td p-flows__num">{{ rows[item.index]!.original.dur }} ms</span>
                <span v-else-if="column.id === 'source'" class="p-flows__td p-flows__faint">{{ rows[item.index]!.original.source }}</span>
                <span v-else class="p-flows__td p-flows__num p-flows__faint">{{ clock(rows[item.index]!.original.ts) }}</span>
              </template>
            </template>
          </div>
        </div>
      </ContextMenuTrigger>

      <ContextMenuContent v-if="menuRow" class="w-64">
        <ContextMenuLabel class="p-flows__menu-label">{{ menuRow.method }} {{ menuRow.host }}</ContextMenuLabel>

        <ContextMenuItem @select="emit('repeat', menuRow, false)">
          <PIcon name="arrow-right" :size="14" />
          Send to Repeater
          <ContextMenuShortcut>R</ContextMenuShortcut>
        </ContextMenuItem>

        <ContextMenuItem @select="emit('repeat', menuRow, true)">
          <PIcon name="refresh" :size="14" />
          Replay now
          <ContextMenuShortcut>⇧R</ContextMenuShortcut>
        </ContextMenuItem>

        <ContextMenuItem @select="emit('compare', menuRow)">
          <PIcon name="layers" :size="14" />
          Compare
        </ContextMenuItem>

        <ContextMenuItem @select="actions.scanHost(menuRow)">
          <PIcon name="scan" :size="14" />
          Scan {{ menuRow.host }}…
        </ContextMenuItem>

        <ContextMenuSeparator class="bg-hair" />

        <ContextMenuItem @select="actions.copyUrl(menuRow)">
          <PIcon name="copy" :size="14" />
          Copy URL
        </ContextMenuItem>

        <ContextMenuItem @select="actions.copyCurl(menuRow)">
          <PIcon name="command" :size="14" />
          Copy as cURL
        </ContextMenuItem>

        <ContextMenuItem class="p-flows__risky" @select="actions.copyCurl(menuRow, true)">
          <PIcon name="eye" :size="14" />
          Copy as cURL with secrets
        </ContextMenuItem>

        <ContextMenuSeparator class="bg-hair" />

        <ContextMenuItem v-if="!menuRow.in_scope" @select="actions.addToScope(menuRow.host)">
          <PIcon name="target" :size="14" />
          Add host to scope
        </ContextMenuItem>

        <ContextMenuItem v-else @select="actions.removeFromScope(menuRow.host)">
          <PIcon name="target" :size="14" />
          Remove host from scope
        </ContextMenuItem>

        <ContextMenuItem @select="actions.excludeHost(menuRow.host)">
          <PIcon name="close" :size="14" />
          Exclude host from scope
        </ContextMenuItem>

        <ContextMenuItem @select="emit('filterHost', menuRow.host)">
          <PIcon name="filter" :size="14" />
          Show only this host
        </ContextMenuItem>
      </ContextMenuContent>
    </ContextMenu>
  </div>
</template>

<style scoped>
.p-flows {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: auto;
  outline: none;
  contain: strict;
}

.p-flows__head {
  position: sticky;
  top: 0;
  z-index: 2;
  display: grid;
  height: 34px;
  padding: 0 8px;
  background: var(--surface);
  box-shadow: inset 0 -1px 0 var(--line);
}

.p-flows__th {
  position: relative;
  display: flex;
  align-items: center;
  min-width: 0;
  padding: 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
  cursor: grab;
  user-select: none;
}

.p-flows__th.is-end {
  justify-content: flex-end;
}

.p-flows__th.is-sorted {
  color: var(--fg-muted);
}

.p-flows__th.is-drop:hover {
  box-shadow: inset 2px 0 0 var(--accent);
}

.p-flows__sort {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  letter-spacing: inherit;
  text-transform: inherit;
}

.p-flows__sort:hover {
  color: var(--fg-muted);
}

.p-flows__arrow {
  transition: transform var(--dur) var(--ease-out);
}

.p-flows__arrow.is-asc {
  transform: rotate(180deg);
}

.p-flows__resize {
  position: absolute;
  top: 8px;
  right: 0;
  bottom: 8px;
  width: 7px;
  cursor: col-resize;
  touch-action: none;
}

.p-flows__resize::after {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  left: 3px;
  width: 1px;
  background: var(--line);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-flows__resize:hover::after,
.p-flows__resize.is-resizing::after {
  background: var(--accent);
}

.p-flows__body {
  position: relative;
  margin: 4px 0;
}

.p-flows__row {
  position: absolute;
  top: 0;
  left: 8px;
  right: 8px;
  display: grid;
  align-items: center;
  height: 32px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  color: var(--fg);
  cursor: default;
  transition: background-color 80ms var(--ease);
}

.p-flows__row:hover {
  background: var(--hover);
}

.p-flows__row.is-selected {
  background: var(--active);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-flows__row[data-state='open'] {
  background: var(--active);
}

.is-highlighting .p-flows__row:not(.is-scope) {
  color: var(--fg-subtle);
}

.is-highlighting .p-flows__row.is-scope::before {
  content: '';
  position: absolute;
  left: 0;
  top: 9px;
  bottom: 9px;
  width: 2px;
  border-radius: 2px;
  background: var(--accent);
}

.p-flows__td {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 0 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-flows__mono {
  font-family: var(--font-mono);
  font-size: 12px;
  display: block;
  line-height: 32px;
}

.p-flows__num {
  justify-content: flex-end;
  font-variant-numeric: tabular-nums;
  color: var(--fg-muted);
}

.p-flows__faint {
  color: var(--fg-faint);
}

.p-flows__host {
  color: var(--fg-muted);
}

.p-flows__lock {
  flex-shrink: 0;
  color: var(--fg-faint);
}

.p-flows__method {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 7px;
  border-radius: 6px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: var(--m-other);
  background: rgba(255, 255, 255, 0.05);
}

.p-flows__method.tok-method-get {
  color: var(--m-get);
  background: rgba(134, 199, 154, 0.1);
}

.p-flows__method.tok-method-post {
  color: var(--m-post);
  background: rgba(228, 169, 87, 0.1);
}

.p-flows__method.tok-method-put,
.p-flows__method.tok-method-patch {
  color: var(--m-put);
  background: rgba(180, 165, 230, 0.1);
}

.p-flows__method.tok-method-delete {
  color: var(--m-delete);
  background: rgba(240, 122, 102, 0.1);
}

.p-flows__risky {
  color: var(--warn);
}

.p-flows__menu-label {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
  color: var(--fg-faint);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
