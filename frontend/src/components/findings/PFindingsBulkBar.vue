<script setup lang="ts">
/**
 * Bulk classification of the selected findings: set their status,
 * severity or assignee in one request (the backend applies it to every
 * one; an empty assignee unassigns them), or clear the selection.
 * Escape clears it too.
 */

import PButton from '@/components/atoms/PButton.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PFindingAssignee from './PFindingAssignee.vue'
import type { FindingStatus, Severity } from '@/types'
import { SEVERITY_OPTIONS, STATUS_OPTIONS } from '@/utils/findingView'

interface Props {
  count: number
  busy:  boolean
  names: string[]
}

defineProps<Props>()

const emit = defineEmits<{
  status:   [value: FindingStatus]
  severity: [value: Severity]
  assign:   [name: string | null]
  clear:    []
}>()
</script>

<template>
  <div class="p-findings-bulk" role="toolbar" :aria-label="`${count} findings selected`" @keydown.esc="emit('clear')">
    <strong>{{ count }} selected</strong>
    <label>
      <span>Status</span>
      <PSelect model-value="" :options="STATUS_OPTIONS" :disabled="busy" size="sm" @update:model-value="(value) => emit('status', value as FindingStatus)" />
    </label>
    <label>
      <span>Severity</span>
      <PSelect model-value="" :options="SEVERITY_OPTIONS" :disabled="busy" size="sm" @update:model-value="(value) => emit('severity', value as Severity)" />
    </label>
    <label>
      <span>Assign</span>
      <PFindingAssignee class="p-findings-bulk__assign" :value="null" :names="names" :disabled="busy" placeholder="Name" label="Assign the selected findings" @save="(name) => emit('assign', name)" />
    </label>
    <PButton variant="ghost" size="sm" :disabled="busy" @click="emit('assign', null)">Unassign</PButton>
    <span class="p-findings-bulk__spacer" />
    <PButton variant="ghost" size="sm" @click="emit('clear')">Clear selection</PButton>
  </div>
</template>

<style scoped>
.p-findings-bulk {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--line);
  background: var(--accent-soft);
  font-size: 12.5px;
  color: var(--fg);
}

.p-findings-bulk label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--fg-muted);
}

.p-findings-bulk__assign {
  width: 140px;
}

.p-findings-bulk__spacer {
  flex: 1;
}
</style>
