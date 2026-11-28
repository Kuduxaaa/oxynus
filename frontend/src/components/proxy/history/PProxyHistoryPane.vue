<script setup lang="ts">
/**
 * HTTP history: one compact toolbar (search, method, status and tag
 * filters, saved views, column layout), the virtualized table and the
 * resizable request panel.
 *
 * The scope view (all, in scope, bookmarked or a saved view) and the host
 * filter come from the proxy sidebar; the other filters are local to this
 * pane. The backend evaluates every filter, and scrolling near the end
 * loads older matching pages. Several rows can be selected for batch
 * bookmarking, tagging and deleting (always confirmed in place). The
 * open request, the selection, the first rows and the filters are
 * published to the workspace context, so an agent knows what is shown.
 */

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import PFlowDeleteConfirm from './PFlowDeleteConfirm.vue'
import PFlowTable from './PFlowTable.vue'
import PHistoryBulkBar from './PHistoryBulkBar.vue'
import PHistoryDetailAside from './PHistoryDetailAside.vue'
import PHistoryEmpty from './PHistoryEmpty.vue'
import PHistoryToolbar from './PHistoryToolbar.vue'
import type { HistoryViewQuery } from '@/api/annotationTypes'
import { useHistoryFilters } from '@/composables/useHistoryFilters'
import { useHistoryRowActions } from '@/composables/useHistoryRowActions'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { isTyping, useHistorySelection } from '@/composables/useHistorySelection'
import { useFlowDeleteStore } from '@/stores/flowDelete'
import { useHistoryStore } from '@/stores/history'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'
import { tagIdsFromQuery } from '@/utils/annotationObjects'
import { flowItem, historyFilters } from '@/utils/agent/contextParts'
import type { HistoryScope } from '@/utils/historyQuery'

interface Props {
  host?:      string | null
  scope?:     HistoryScope
  viewQuery?: HistoryViewQuery | null
}

const props = withDefaults(defineProps<Props>(), {
  host:      null,
  scope:     'all',
  viewQuery: null,
})

const emit = defineEmits<{
  'update:host':  [value: string | null]
  'update:scope': [value: HistoryScope]
  repeat:         [send: boolean]
  compared:       [full: boolean]
}>()

const proxy = useProxyStore()
const history = useHistoryStore()
const flowDelete = useFlowDeleteStore()
const ui = useUiStore()

const toolbar = ref<InstanceType<typeof PHistoryToolbar> | null>(null)
const noteFocus = ref<number>(0)

const { search, methods, statuses, tagIds, kinds, filters, filtered, activeFilters, clearFilters } = useHistoryFilters({
  host:        () => props.host,
  scope:       () => props.scope,
  viewQuery:   () => props.viewQuery,
  clearHost:   () => emit('update:host', null),
  initialTags: tagIdsFromQuery(useRoute().query.tag),
})

const selection = useHistorySelection(filtered)

const { repeat, compare } = useHistoryRowActions({
  repeat:   (send) => emit('repeat', send),
  compared: (full) => emit('compared', full),
})

const openRow = computed<ProxyEntry | undefined>(() => history.rows.find((row) => row.id === proxy.selectedId) ?? proxy.selected)

const total = computed<number>(() => proxy.hosts.reduce((sum, host) => sum + host.count, 0))

const narrowed = computed<boolean>(() => history.filtered || statuses.value.size > 0)

useContextPart('proxy.history', () => ({
  open:      openRow.value && !selection.multi.value ? [{ kind: 'flow', id: openRow.value.id }] : [],
  selection: { refs: selection.multi.value ? [...selection.ids.value].map((id) => ({ kind: 'flow' as const, id })) : [] },
  visible:   { items: filtered.value.slice(0, 50).map(flowItem), total: narrowed.value ? filtered.value.length : total.value },
  filters:   historyFilters(filters.value),
}))

function writeNote(row: ProxyEntry): void {
  proxy.select(row.id).catch(ui.fail)
  noteFocus.value += 1
}

function openTags(): void {
  if (selection.multi.value) {
    selection.bulkTags.value = true
  } else {
    selection.panelTags.value = true
  }
}

function showAll(): void {
  clearFilters()
  emit('update:scope', 'all')
}

function loadOlder(): void {
  if (!history.loading && !history.exhausted) {
    history.loadOlder().catch(ui.fail)
  }
}

/**
 * "/" focuses the search field; B, T and Esc act on the selection.
 */
function onKeydown(event: KeyboardEvent): void {
  if (event.key === '/' && !isTyping(event.target)) {
    event.preventDefault()
    toolbar.value?.focusSearch()

    return
  }

  selection.onKeydown(event)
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
      v-model:tag-ids="tagIds"
      v-model:kinds="kinds"
      :host="host"
      :filters="filters"
      :view-query="viewQuery"
      :active-filters="activeFilters"
      :shown="narrowed ? filtered.length : total"
      :more="narrowed && !history.exhausted"
      :total="total"
      :selected-ids="selection.multi.value ? [...selection.ids.value] : []"
      @clear-host="emit('update:host', null)"
      @clear="clearFilters"
      @saved="(id: number) => emit('update:scope', `view:${id}`)"
    />

    <div class="p-history__body">
      <div v-if="!filtered.length && history.loading" class="p-history__none">
        <span class="p-history__spinner" />
      </div>

      <div v-else-if="!filtered.length" class="p-history__none">
        {{ scope === 'bookmarked' ? 'No bookmarked requests yet. Press B on a request to bookmark it.' : 'No requests match these filters.' }}
        <button v-if="activeFilters || scope !== 'all'" type="button" @click="showAll">Show all traffic</button>
      </div>

      <PFlowTable
        v-else
        :rows="filtered"
        :selected-id="proxy.selectedId"
        :selected-ids="selection.ids.value"
        @select="selection.select"
        @note="writeNote"
        @tags="openTags"
        @repeat="repeat"
        @filter-host="(value: string) => emit('update:host', value)"
        @compare="compare"
        @near-end="loadOlder"
      />

      <PHistoryDetailAside
        v-model:tags-open="selection.panelTags.value"
        :request="selection.multi.value ? undefined : openRow"
        :note-focus="noteFocus"
        @repeat="(send: boolean) => emit('repeat', send)"
      />

      <Transition name="p-history__bulk" mode="out-in">
        <PFlowDeleteConfirm v-if="flowDelete.pending" />
        <PHistoryBulkBar
          v-else-if="selection.multi.value"
          v-model:tags-open="selection.bulkTags.value"
          :rows="selection.selectedRows.value"
          @clear="selection.clear"
        />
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
  position: relative;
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

.p-history__spinner {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1.5px solid var(--line-strong);
  border-top-color: var(--fg-muted);
  animation: p-history-spin 700ms linear infinite;
}

@keyframes p-history-spin {
  to {
    transform: rotate(360deg);
  }
}

.p-history__bulk-enter-active,
.p-history__bulk-leave-active {
  transition:
    opacity var(--dur) var(--ease-out),
    transform var(--dur-slow) var(--ease-out);
}

.p-history__bulk-enter-from,
.p-history__bulk-leave-to {
  opacity: 0;
  transform: translate(-50%, 10px);
}
</style>
