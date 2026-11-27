<script setup lang="ts">
/**
 * HTTP history as a virtualized data table.
 *
 * Only the rows in view are rendered, so tens of thousands of captured
 * requests scroll smoothly. Columns sort on click, resize from their right
 * edge, reorder by dragging the header, and can be shown or hidden; the
 * layout is remembered. Click selects a row, Ctrl/Cmd+click and
 * Shift+click select several (`selectedIds`); arrow keys move the
 * selection, R sends the row to the repeater, and a right click opens the
 * actions of the row or of the selected rows. Scrolling near the end asks
 * for older history (`nearEnd`).
 */

import { computed, ref, watch } from 'vue'
import { useVirtualizer } from '@tanstack/vue-virtual'
import PFlowCell from './PFlowCell.vue'
import PFlowRowMenu from './PFlowRowMenu.vue'
import PFlowTableHead from './PFlowTableHead.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useFlowTable } from '@/composables/useFlowTable'
import { useFlowTableKeys } from '@/composables/useFlowTableKeys'
import type { ProxyEntry } from '@/types'
import { selectMode, type SelectMode } from '@/utils/rowSelection'

interface Props {
  rows:        ProxyEntry[]
  selectedId:  number | null
  selectedIds: Set<number>
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select:     [entry: ProxyEntry, mode: SelectMode, ordered: number[]]
  repeat:     [entry: ProxyEntry, send: boolean]
  note:       [entry: ProxyEntry]
  tags:       []
  filterHost: [host: string]
  compare:    [entry: ProxyEntry]
  nearEnd:    []
}>()

const ROW_HEIGHT = 32

const { table, rows, visibleColumns, gridTemplate, minWidth, prefs } = useFlowTable(() => props.rows)

const scroller = ref<HTMLElement | null>(null)
const menuRow = ref<ProxyEntry | null>(null)

const virtualizer = useVirtualizer(
  computed(() => ({
    count:            rows.value.length,
    getScrollElement: () => scroller.value,
    estimateSize:     () => ROW_HEIGHT,
    overscan:         14,
  })),
)

const orderedIds = (): number[] => rows.value.map((row) => row.original.id)

const menuTargets = computed<ProxyEntry[]>(() => {
  if (!menuRow.value) {
    return []
  }

  return props.selectedIds.has(menuRow.value.id) && props.selectedIds.size > 1
    ? props.rows.filter((row) => props.selectedIds.has(row.id))
    : [menuRow.value]
})

function pick(entry: ProxyEntry, event: MouseEvent): void {
  emit('select', entry, selectMode(event), orderedIds())
}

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

  if (!props.selectedIds.has(menuRow.value.id)) {
    emit('select', menuRow.value, 'single', orderedIds())
  }
}

const { onKeydown } = useFlowTableKeys({
  ordered:  () => rows.value.map((row) => row.original),
  selected: () => props.selectedId,
  select:   (entry, mode, ordered) => emit('select', entry, mode, ordered),
  repeat:   (entry, send) => emit('repeat', entry, send),
})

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
    @mousedown="(event: MouseEvent) => event.shiftKey && event.preventDefault()"
  >
    <PFlowTableHead :table="table" :grid-template="gridTemplate" :min-width="minWidth" />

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
              'is-checked': selectedIds.size > 1 && selectedIds.has(rows[item.index]?.original.id ?? -1),
              'is-scope': rows[item.index]?.original.in_scope,
              'is-error': rows[item.index]?.original.error,
            }"
            role="row"
            :aria-rowindex="item.index + 1"
            :aria-selected="rows[item.index]?.original.id === selectedId"
            :data-row="rows[item.index]?.original.id"
            :style="{ transform: `translateY(${item.start}px)`, gridTemplateColumns: gridTemplate }"
            @click="(event: MouseEvent) => rows[item.index] && pick(rows[item.index]!.original, event)"
            @dblclick="rows[item.index] && emit('repeat', rows[item.index]!.original, false)"
          >
            <template v-if="rows[item.index]">
              <PFlowCell v-for="column in visibleColumns" :key="column.id" :column="column.id" :entry="rows[item.index]!.original" />
            </template>
          </div>
        </div>
      </ContextMenuTrigger>

      <PFlowRowMenu
        v-if="menuRow"
        :row="menuRow"
        :targets="menuTargets"
        @note="(entry: ProxyEntry) => emit('note', entry)"
        @tags="emit('tags')"
        @repeat="(entry: ProxyEntry, send: boolean) => emit('repeat', entry, send)"
        @compare="(entry: ProxyEntry) => emit('compare', entry)"
        @filter-host="(host: string) => emit('filterHost', host)"
      />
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

.p-flows__row.is-checked {
  background: color-mix(in srgb, var(--accent) 9%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 22%, transparent);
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
</style>
