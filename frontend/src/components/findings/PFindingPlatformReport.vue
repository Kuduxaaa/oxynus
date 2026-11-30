<script setup lang="ts">
/**
 * The finding's report for its bug bounty platform: **Prepare report**
 * opens the draft with its readiness checks (`PReportDraftPanel`), and
 * once your reports are synced, the platform report it was submitted as
 * can be picked (same program first) with its state as the platform
 * gives it.
 */

import { computed, onMounted, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PReportDraftPanel from './PReportDraftPanel.vue'
import { bountyApi } from '@/api/resources'
import type { ExternalReport } from '@/api/bountyTypes'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import type { Finding } from '@/types'

const props = defineProps<{ finding: Finding }>()

const ui = useUiStore()
const vaults = useVaultsStore()

const reports = ref<ExternalReport[]>([])
const current = ref<number | null>(props.finding.external_report_id)
const drafting = ref<boolean>(false)

const linked = computed<ExternalReport | null>(() => reports.value.find((row) => row.id === current.value) ?? null)
const options = computed(() => [{ value: '', label: 'Not submitted yet' }, ...reports.value.map((row) => ({ value: String(row.id), label: `#${row.provider_id} · ${row.title.slice(0, 60)} (${row.state.replace(/[-_]/g, ' ')})` }))])

onMounted(async () => {
  reports.value = await bountyApi.reports().catch(() => [])
})

async function pick(value: string): Promise<void> {
  const vaultId = vaults.activeId

  if (vaultId === null) return

  const next = value ? Number(value) : null

  try {
    await bountyApi.linkReport(vaultId, props.finding.id, next)
    current.value = next
    ui.notify(next ? 'Linked to the platform report' : 'Unlinked from the platform report')
  } catch (failure) {
    ui.fail(failure)
  }
}
</script>

<template>
  <section class="p-platform-report">
    <h3>Platform report</h3>
    <PButton variant="ghost" size="sm" :disabled="vaults.activeId === null" @click="drafting = true">Prepare report…</PButton>
    <PSelect v-if="reports.length" :model-value="current === null ? '' : String(current)" :options="options" size="sm" label="Platform report" @update:model-value="(value) => pick(String(value))" />
    <p v-if="linked">
      State on the platform: <strong>{{ linked.state.replace(/[-_]/g, ' ') }}</strong>
      · <a :href="linked.url" target="_blank" rel="noopener noreferrer">Open report #{{ linked.provider_id }}</a>
    </p>
    <PReportDraftPanel v-if="drafting && vaults.activeId !== null" :open="true" :vault-id="vaults.activeId" :finding-id="finding.id" @update:open="(value) => !value && (drafting = false)" />
  </section>
</template>

<style scoped>
.p-platform-report p {
  margin: 8px 0 0;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-platform-report strong {
  text-transform: capitalize;
  color: var(--fg);
}

.p-platform-report a {
  color: var(--accent);
}
</style>
