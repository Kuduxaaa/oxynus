<script setup lang="ts">
/**
 * HTTP history as a virtualized data table.
 *
 * Only the rows in view are rendered, so tens of thousands of captured
 * requests scroll smoothly. Columns sort on click (on the server for
 * the columns it can order by, `utils/historySort`), resize from their right
 * edge, reorder by dragging the header, and can be shown or hidden; the
 * layout is remembered. Click selects a row, Ctrl/Cmd+click and
 * Shift+click select several (`selectedIds`); arrow keys move the
 * selection, R sends the row to the repeater, and a right click opens the
 * actions of the row or of the selected rows. Scrolling near the end asks
 * for older history (`nearEnd`). The selected row is kept in view when
 * it changes and when the table is resized under it (`useRowReveal`).
 * Columns are fitted to the table's own width (`utils/flowFit`): Tags
 * only shows while a row has a tag, and Status, Size and Time are never cut.
 */

import { computed, ref, watch } from 'vue'
import { useVirtualizer } from '@tanstack/vue-virtual'
import { useElementSize } from '@vueuse/core'
import PFlowCell from './PFlowCell.vue'
import PFlowRowMenu from './PFlowRowMenu.vue'
import PFlowTableHead from './PFlowTableHead.vue'
import './flow-table.css'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useFlowTable } from '@/composables/useFlowTable'
import { useFlowTableKeys } from '@/composables/useFlowTableKeys'
import { useRowReveal } from '@/composables/useRowReveal'
import type { ProxyEntry } from '@/types'
import { rowFromEvent, selectMode, type SelectMode } from '@/utils/rowSelection'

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

const scroller = ref<HTMLElement | null>(null)

const { width } = useElementSize(scroller)

const { table, rows, visibleColumns, gridTemplate, minWidth, prefs } = useFlowTable(() => props.rows, () => Math.max(0, width.value - 16))

const body = ref<HTMLElement | null>(null)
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

useRowReveal({
  scroller,
  body,
  rowHeight: ROW_HEIGHT,
  bodyGap:   4,
  selected:  () => props.selectedId,
  indexOf:   (id) => rows.value.findIndex((row) => row.original.id === id),
})

function onContextMenu(event: MouseEvent): void {
  menuRow.value = rowFromEvent(event, props.rows)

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
    <PFlowTableHead :table="table" :shown="visibleColumns.map((column) => column.id)" :grid-template="gridTemplate" :min-width="minWidth" />

    <ContextMenu :modal="false">
      <ContextMenuTrigger as-child>
        <div
          ref="body"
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
