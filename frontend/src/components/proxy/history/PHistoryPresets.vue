<script setup lang="ts">
/**
 * Presets dropdown of the HTTP history toolbar: picking one replaces the
 * search, method and status filters with the preset's
 * (`utils/historyPresets`); the button names the preset the filters
 * currently match.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { StatusClass } from '@/utils/historyQuery'
import { activePreset, HISTORY_PRESETS, presetFilters, type HistoryPreset } from '@/utils/historyPresets'

const search = defineModel<string>('search', { required: true })
const methods = defineModel<Set<string>>('methods', { required: true })
const statuses = defineModel<Set<StatusClass>>('statuses', { required: true })

const current = computed(() => activePreset({ search: search.value, methods: methods.value, statuses: statuses.value }))

function choose(item: HistoryPreset): void {
  const next = presetFilters(item)

  search.value = next.search
  methods.value = next.methods
  statuses.value = next.statuses
}
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-history__preset" :class="{ 'is-set': current }" :aria-label="current ? `Preset: ${current.label}` : 'Filter presets'">
        <PIcon name="filter" :size="13" />
        <b v-if="current">{{ current.label }}</b>
        <span v-else>Presets</span>
        <PIcon name="chevron-down" :size="12" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="start" class="w-60">
      <DropdownMenuItem v-for="item in HISTORY_PRESETS" :key="item.id" @select="choose(item)">
        <span class="p-history__preset-label">{{ item.label }}</span>
        <code v-if="item.search" class="p-history__preset-hint">{{ item.search }}</code>
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-history__preset {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 10px;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-subtle);
  white-space: nowrap;
}

.p-history__preset:hover,
.p-history__preset[data-state='open'] {
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg-muted);
}

.p-history__preset.is-set {
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-history__preset b {
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
  color: var(--fg);
}

.p-history__preset-label {
  flex: 1;
}

.p-history__preset-hint {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}
</style>
