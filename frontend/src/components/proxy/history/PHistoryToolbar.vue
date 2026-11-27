<script setup lang="ts">
/**
 * Toolbar of the HTTP history: search, method and status filters, the
 * sidebar's host filter as a removable chip, Clear, the request count
 * and the table settings. `focusSearch()` is exposed for the pane's `/`
 * shortcut.
 */

import { ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PHistoryColumnsMenu from './PHistoryColumnsMenu.vue'
import PHistoryFilterMenu from './PHistoryFilterMenu.vue'
import PHistorySearch from './PHistorySearch.vue'
import { HISTORY_METHODS, HISTORY_STATUSES, toggled, type StatusClass } from '@/composables/useHistoryFilters'

interface Props {
  host:          string | null
  activeFilters: number
  shown:         number
  total:         number
}

defineProps<Props>()

const emit = defineEmits<{
  clearHost: []
  clear:     []
}>()

const search = defineModel<string>('search', { required: true })
const methods = defineModel<Set<string>>('methods', { required: true })
const statuses = defineModel<Set<StatusClass>>('statuses', { required: true })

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

    <button v-if="host" type="button" class="p-history__chip" @click="emit('clearHost')">
      {{ host }}
      <PIcon name="close" :size="11" />
    </button>

    <button v-if="activeFilters" type="button" class="p-history__clear" @click="emit('clear')">Clear</button>

    <span class="p-history__spacer" />

    <span class="p-history__count">
      <b>{{ shown.toLocaleString() }}</b>
      <template v-if="shown !== total"> of {{ total.toLocaleString() }}</template>
      {{ shown === 1 ? 'request' : 'requests' }}
    </span>

    <PHistoryColumnsMenu />
  </div>
</template>

<style scoped>
.p-history__toolbar {
  display: flex;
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
</style>
