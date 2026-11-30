<script setup lang="ts">
/**
 * Review before a finding export: how many of the selected findings
 * carry credentials, of which kinds and in which fields, and which
 * findings they are, then what the export does with them. A masked
 * export masks them; an export as recorded (when the policy allows it)
 * names how many credentials leave the machine and asks for that
 * explicitly. Nothing is exported until you choose.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import { findingsApi } from '@/api/resources'
import type { ExportReview } from '@/api/types'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import type { FindingExportFilters, FindingExportFormat } from '@/utils/findingExport'
import { exportQuery } from '@/utils/findingExport'

interface Props {
  open:    boolean
  format:  FindingExportFormat
  reveal:  boolean
  filters: FindingExportFilters
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean]; confirm: [format: FindingExportFormat, reveal: boolean] }>()

const ui = useUiStore()
const vaults = useVaultsStore()

const review = ref<ExportReview | null>(null)
const acknowledged = ref<boolean>(false)

const total = computed<number>(() => Object.values(review.value?.by_kind ?? {}).reduce((sum, count) => sum + count, 0))
const kinds = computed(() => Object.entries(review.value?.by_kind ?? {}).sort((a, b) => b[1] - a[1]))
const ready = computed<boolean>(() => review.value !== null && (!props.reveal || !total.value || acknowledged.value))

watch(() => props.open, async (open) => {
  acknowledged.value = false
  review.value = null

  if (!open || vaults.activeId === null) return

  try {
    review.value = await findingsApi.reviewExport(vaults.activeId, exportQuery(props.filters))
  } catch (failure) {
    ui.fail(failure)
  }
}, { immediate: true })

function confirm(): void {
  emit('confirm', props.format, props.reveal)
  emit('update:open', false)
}
</script>

<template>
  <PComposer :open="open" title="Review export" icon="shield" :description="`${format.toUpperCase()} of the findings shown, ${reveal ? 'as recorded' : 'with credentials masked'}`" @update:open="(value) => emit('update:open', value)">
    <div v-if="review" class="p-export-review">
      <p class="p-export-review__lead">
        <strong>{{ review.findings }} {{ review.findings === 1 ? 'finding' : 'findings' }}</strong>
        <template v-if="review.with_secrets">, {{ review.with_secrets }} with {{ total }} {{ total === 1 ? 'credential' : 'credentials' }}.</template>
        <template v-else>, no credentials found.</template>
      </p>

      <template v-if="review.with_secrets">
        <ul class="p-export-review__kinds">
          <li v-for="[kind, count] in kinds" :key="kind"><code>{{ kind }}</code> × {{ count }}</li>
        </ul>

        <ul class="p-export-review__items" aria-label="Findings with credentials">
          <li v-for="item in review.items" :key="item.id">#{{ item.id }} · {{ item.title }} <small>in {{ item.fields.join(', ').replace(/_/g, ' ') }}</small></li>
        </ul>

        <p v-if="!reveal" class="p-export-review__note">They are masked in the export, as the export policy says.</p>
        <label v-else class="p-export-review__ack">
          <input v-model="acknowledged" type="checkbox" />
          Export these {{ total }} credentials unmasked. Anyone with the file can use them.
        </label>
      </template>

      <footer>
        <PButton variant="ghost" size="sm" @click="emit('update:open', false)">Cancel</PButton>
        <PButton variant="accent" size="sm" :disabled="!ready" @click="confirm">{{ reveal ? 'Export as recorded' : 'Export masked' }}</PButton>
      </footer>
    </div>
    <p v-else class="p-export-review__note">Checking what the export would carry…</p>
  </PComposer>
</template>

<style scoped>
.p-export-review {
  display: flex;
  flex-direction: column;
  gap: 12px;
  font-size: 13px;
}

.p-export-review__lead {
  margin: 0;
}

.p-export-review__kinds,
.p-export-review__items {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-export-review__kinds {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-export-review__kinds li {
  padding: 2px 8px;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  font-size: 12px;
}

.p-export-review__kinds code {
  font-family: var(--font-mono);
}

.p-export-review__items {
  max-height: 220px;
  overflow: auto;
  font-size: 12.5px;
}

.p-export-review__items li {
  padding: 4px 0;
  border-bottom: 1px solid var(--line);
}

.p-export-review__items small {
  color: var(--fg-faint);
}

.p-export-review__note {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-export-review__ack {
  display: flex;
  gap: 8px;
  font-size: 12.5px;
  color: var(--err);
}

.p-export-review footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
