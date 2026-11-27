<script setup lang="ts">
/**
 * HTTP history: one compact toolbar (search, method and status filters,
 * column layout), the virtualized table and the resizable request panel.
 *
 * The scope view and host filter come from the proxy sidebar; search,
 * method and status are local to this pane. Filters apply to the loaded
 * history; scrolling near the end loads older pages from the backend.
 */

import { onBeforeUnmount, onMounted, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PResizeHandle from '@/components/atoms/PResizeHandle.vue'
import PFlowTable from './PFlowTable.vue'
import PHistoryEmpty from './PHistoryEmpty.vue'
import PHistoryToolbar from './PHistoryToolbar.vue'
import PProxyDetail from './PProxyDetail.vue'
import { useFlowActions } from '@/composables/useFlowActions'
import { useHistoryFilters } from '@/composables/useHistoryFilters'
import { useResizable } from '@/composables/useResizable'
import { useComparerStore } from '@/stores/comparer'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'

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

const proxy = useProxyStore()
const ui = useUiStore()
const actions = useFlowActions()
const comparer = useComparerStore()

const detailPanel = useResizable('proxy-detail', { initial: 520, min: 360, max: 960 })

const toolbar = ref<InstanceType<typeof PHistoryToolbar> | null>(null)

const { search, methods, statuses, filtered, activeFilters, clearFilters } = useHistoryFilters({
  host:        () => props.host,
  inScopeOnly: () => props.inScopeOnly,
  clearHost:   () => emit('update:host', null),
})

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
    toolbar.value?.focusSearch()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <PHistoryEmpty v-if="!proxy.items.length" />

  <div v-else class="p-history">
    <PHistoryToolbar
      ref="toolbar"
      v-model:search="search"
      v-model:methods="methods"
      v-model:statuses="statuses"
      :host="host"
      :active-filters="activeFilters"
      :shown="filtered.length"
      :total="proxy.items.length"
      @clear-host="emit('update:host', null)"
      @clear="clearFilters"
    />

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
</style>
