<script setup lang="ts">
/**
 * Toolbar of the HTTP history: search, type, method, status and tag filters,
 * the sidebar's host filter as a removable chip, Clear, Save view, the
 * request count, the detail layout switch (`layout` slot), HAR import and
 * export, and the table settings. Filters run on the backend, so the
 * count reads "200+" while older matches are still to be loaded.
 * `focusSearch()` is exposed for the pane's `/` shortcut.
 * When the toolbar runs short of room the search field narrows and
 * the count drops its noun, so the controls on the right are never cut.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PHistoryColumnsMenu from './PHistoryColumnsMenu.vue'
import PHistoryFilterMenu from './PHistoryFilterMenu.vue'
import PHistoryPresets from './PHistoryPresets.vue'
import PHistorySearch from './PHistorySearch.vue'
import PSaveViewButton from './PSaveViewButton.vue'
import PHistoryHarMenu from '@/components/proxy/har/PHistoryHarMenu.vue'
import type { HistoryViewQuery } from '@/api/annotationTypes'
import { HISTORY_KINDS, HISTORY_METHODS, HISTORY_STATUSES, toggled, type StatusClass } from '@/composables/useHistoryFilters'
import type { FlowKind } from '@/api/websocketTypes'
import { DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'
import { isFiltered, toFlowQuery, type HistoryFilters } from '@/utils/historyQuery'
import type { HarExportScope } from '@/utils/har'
import { tagHex } from '@/utils/tagColors'

interface Props {
  host:          string | null
  filters:       HistoryFilters
  viewQuery:     HistoryViewQuery | null
  activeFilters: number
  shown:         number
  more:          boolean
  total:         number
  selectedIds:   number[]
}

const props = defineProps<Props>()

const emit = defineEmits<{
  clearHost: []
  clear:     []
  saved:     [id: number]
}>()

const search = defineModel<string>('search', { required: true })
const methods = defineModel<Set<string>>('methods', { required: true })
const statuses = defineModel<Set<StatusClass>>('statuses', { required: true })
const tagIds = defineModel<Set<number>>('tagIds', { required: true })
const kinds = defineModel<Set<FlowKind>>('kinds', { required: true })

const annotations = useAnnotationsStore()
const ui = useUiStore()

const harScope = computed<HarExportScope>(() => ({ query: toFlowQuery(props.filters), ids: props.selectedIds }))
const harFiltered = computed<boolean>(() => isFiltered(harScope.value.query))

const TAG_OPTIONS = computed(() => annotations.tags.map((tag) => ({ id: String(tag.id), label: tag.name })))
const tagKeys = computed<Set<string>>(() => new Set([...tagIds.value].map(String)))

function toggleTag(id: string): void {
  tagIds.value = toggled(tagIds.value, Number(id))
}

const METHOD_OPTIONS = HISTORY_METHODS.map((method) => ({ id: method as string, label: method }))

const searchField = ref<InstanceType<typeof PHistorySearch> | null>(null)

function focusSearch(): void {
  searchField.value?.focus()
}

defineExpose({ focusSearch })
</script>

<template>
  <div class="p-history__toolbar">
    <PHistorySearch ref="searchField" v-model="search" />

    <PHistoryPresets v-model:search="search" v-model:methods="methods" v-model:statuses="statuses" />

    <PHistoryFilterMenu
      label="Type"
      :summary="kinds.size === 1 ? HISTORY_KINDS.find((kind) => kinds.has(kind.id))!.label : 'All'"
      :options="HISTORY_KINDS"
      :selected="kinds"
      menu-class="w-44"
      @toggle="(id: FlowKind) => (kinds = toggled(kinds, id))"
    />

    <PHistoryFilterMenu
      label="Method"
      :summary="methods.size ? [...methods].join(', ') : 'All'"
      :options="METHOD_OPTIONS"
      :selected="methods"
      menu-class="w-44"
      @toggle="(id: string) => (methods = toggled(methods, id))"
    >
      <template #item="{ option }">
        <span class="tok-method font-mono text-xs" :class="`tok-method-${option.id.toLowerCase()}`">{{ option.label }}</span>
      </template>
    </PHistoryFilterMenu>

    <PHistoryFilterMenu
      label="Status"
      :summary="statuses.size ? `${statuses.size} selected` : 'All'"
      :options="HISTORY_STATUSES"
      :selected="statuses"
      menu-class="w-52"
      @toggle="(id: StatusClass) => (statuses = toggled(statuses, id))"
    />

    <PHistoryFilterMenu
      v-if="annotations.tags.length"
      label="Tags"
      :summary="tagIds.size ? `${tagIds.size} selected` : 'All'"
      :options="TAG_OPTIONS"
      :selected="tagKeys"
      menu-class="w-52"
      @toggle="toggleTag"
    >
      <template #item="{ option }">
        <span class="p-history__tagopt">
          <span :style="{ background: tagHex(annotations.tagById.get(Number(option.id))?.color) }" />
          {{ option.label }}
        </span>
      </template>

      <template #footer>
        <DropdownMenuSeparator class="bg-hair" />
        <DropdownMenuItem @select="ui.open('tags')">Manage tags…</DropdownMenuItem>
      </template>
    </PHistoryFilterMenu>

    <button v-if="host" type="button" class="p-history__chip" @click="emit('clearHost')">
      {{ host }}
      <PIcon name="close" :size="11" />
    </button>

    <button v-if="activeFilters" type="button" class="p-history__clear" @click="emit('clear')">Clear</button>

    <span class="p-history__spacer" />

    <PSaveViewButton v-if="activeFilters || filters.scope !== 'all'" :filters="filters" :view-query="viewQuery" @saved="(id: number) => emit('saved', id)" />

    <span class="p-history__count">
      <b>{{ shown.toLocaleString() }}{{ more ? '+' : '' }}</b>
      <template v-if="shown !== total || more"> of {{ total.toLocaleString() }}</template>
      <span class="p-history__noun">{{ shown === 1 && !more ? 'request' : 'requests' }}</span>
    </span>

    <slot name="layout" />

    <PHistoryHarMenu :scope="harScope" :filtered="harFiltered" />

    <PHistoryColumnsMenu />
  </div>
</template>

<style scoped>
.p-history__toolbar {
  display: flex;
  container-type: inline-size;
  align-items: center;
  gap: 6px;
  height: 52px;
  flex-shrink: 0;
  padding: 0 12px 0 16px;
  border-bottom: 1px solid var(--line);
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

.p-history__tagopt {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.p-history__tagopt span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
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

.p-history__noun {
  margin-left: 0.3em;
}

.p-history__count b {
  font-weight: 500;
  color: var(--fg-muted);
  font-variant-numeric: tabular-nums;
}

@container (max-width: 780px) {
  .p-history__noun {
    display: none;
  }
}

@media (max-width: 1366px) {
  .p-history__toolbar {
    height: 46px;
    padding: 0 10px 0 12px;
  }
}

@media (max-width: 899.98px) {
  .p-history__toolbar {
    flex-wrap: wrap;
    height: auto;
    min-height: 52px;
    padding: 8px 12px;
  }

  .p-history__toolbar > * {
    flex-shrink: 0;
  }
}
</style>
