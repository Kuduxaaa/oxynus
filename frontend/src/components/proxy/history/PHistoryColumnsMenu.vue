<script setup lang="ts">
/**
 * Table settings of the HTTP history: which columns are shown (Path is
 * always on), whether in-scope requests are highlighted, and a reset of
 * the remembered layout.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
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

const COLUMN_LABELS: Record<FlowColumn, string> = {
  star:     'Bookmark',
  tags:     'Tags',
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

const prefs = useFlowTablePrefs()
</script>

<template>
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
</template>

<style scoped>
.p-history__menu-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}
</style>
