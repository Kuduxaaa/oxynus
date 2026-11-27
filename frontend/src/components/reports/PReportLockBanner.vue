<script setup lang="ts">
/**
 * Shown over a final report: it is locked (read-only) since it was
 * finalised, comments can still be added, and Reopen moves it back to
 * draft so it can change again.
 */

import { ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Report } from '@/api/reportTypes'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'

interface Props {
  report: Report
}

const props = defineProps<Props>()

const reports = useReportsStore()
const ui = useUiStore()

const busy = ref<boolean>(false)

async function reopen(): Promise<void> {
  busy.value = true

  try {
    await reports.setStatus('draft')
    ui.notify('Reopened as a draft')
  } catch (failure) {
    ui.fail(failure)
  } finally {
    busy.value = false
  }
}

function when(): string {
  return props.report.finalized_at ? new Date(props.report.finalized_at).toLocaleString() : ''
}
</script>

<template>
  <div class="p-lock" role="status">
    <PIcon name="lock" :size="14" />
    <span>
      <strong>Final, locked{{ when() ? ` since ${when()}` : '' }}.</strong>
      Sections and details are read-only; comments can still be added.
    </span>
    <button type="button" :disabled="busy" @click="reopen">Reopen as draft</button>
  </div>
</template>

<style scoped>
.p-lock {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 20px;
  font-size: 12.5px;
  color: var(--fg-subtle);
  background: var(--surface-2);
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-lock :deep(svg) {
  flex-shrink: 0;
  color: var(--ok);
}

.p-lock strong {
  font-weight: 600;
  color: var(--fg);
}

.p-lock span {
  flex: 1;
  min-width: 0;
}

.p-lock button {
  flex-shrink: 0;
  height: 26px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-weight: 600;
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-lock button:hover:not(:disabled) {
  background: var(--hover);
}
</style>
