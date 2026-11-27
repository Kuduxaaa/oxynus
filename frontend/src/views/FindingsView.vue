<script setup lang="ts">
/**
 * Findings view — cross-target severity-sorted list with filters and inspector.
 *
 * Lists the findings of the active vault. Export downloads the findings
 * currently visible under the filters as JSON.
 */
import { computed, ref } from 'vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PFindingsTable from '@/components/organisms/PFindingsTable.vue'
import PFindingInspector from '@/components/organisms/PFindingInspector.vue'
import PFilterGroup from '@/components/molecules/PFilterGroup.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useFindingsStore } from '@/stores/findings'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import type { Finding, Severity } from '@/types'

const findings = useFindingsStore()
const targets = useTargetsStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const sev = ref<string>('all')
const status = ref<string>('all')

const SEV_OPTIONS = ['all', 'critical', 'high', 'medium', 'low', 'info'] as const

const STATUS_OPTIONS = [
  'all',
  'new',
  'triaging',
  'validated',
  'reported',
  'accepted',
  'resolved',
  'duplicate',
  'false_positive',
  'wont_fix',
] as const

const filtered = computed<Finding[]>(() =>
  findings.items.filter((f) => {
    const okSev = sev.value === 'all' || f.severity.toLowerCase() === sev.value
    const okStatus = status.value === 'all' || f.status.toLowerCase() === status.value

    return okSev && okStatus
  }),
)

/**
 * Count findings per lowercase key of the given field.
 */
function countBy(field: 'severity' | 'status', keys: readonly string[]): Record<string, number> {
  const acc: Record<string, number> = {}

  for (const key of keys) {
    acc[key] = findings.items.filter((f) => f[field].toLowerCase() === key).length
  }

  return acc
}

const sevCounts = computed<Record<string, number>>(() => countBy('severity', SEV_OPTIONS))
const statusCounts = computed<Record<string, number>>(() => countBy('status', STATUS_OPTIONS))

const breadcrumb = computed(() => [{ label: vaults.active?.name ?? 'No vault' }, { label: 'Findings' }])

function inspect(f: Finding): void {
  findings.inspect(f.id)
}

function record(): void {
  if (!targets.items.length) {
    ui.open('target')
    return
  }

  ui.open('finding')
}

/**
 * Download the visible findings as a JSON file.
 */
function exportJson(): void {
  const name = (vaults.active?.name ?? 'phantom').toLowerCase().replace(/[^a-z0-9]+/g, '-')
  const blob = new Blob([JSON.stringify(filtered.value, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = `${name}-findings.json`
  link.click()

  URL.revokeObjectURL(url)
}
</script>

<template>
  <PSecondaryNav title="Filters" :footer="`${filtered.length} of ${findings.items.length} findings`">
    <PFilterGroup
      v-model="sev"
      label="Severity"
      :options="SEV_OPTIONS"
      :counts="sevCounts"
    >
      <template #option="{ value }">
        <span v-if="value === 'all'">All</span>
        <PSeverityBadge v-else :level="value as Severity | Lowercase<Severity>" variant="dot" />
      </template>
    </PFilterGroup>

    <PFilterGroup
      v-model="status"
      label="Status"
      :options="STATUS_OPTIONS"
      :counts="statusCounts"
    />
  </PSecondaryNav>

  <PMainPanel>
    <PPanelHeader :breadcrumb="breadcrumb" title="Findings">
      <template #subtitle>{{ filtered.length }} matched · sorted by severity</template>

      <template #actions>
        <PButton variant="ghost" :disabled="!filtered.length" @click="exportJson">
          <template #icon><PIcon name="external" :size="12" /></template>
          Export
        </PButton>

        <PButton variant="secondary" :disabled="!vaults.active" @click="record">
          <template #icon><PIcon name="plus" :size="12" /></template>
          Record finding
        </PButton>
      </template>
    </PPanelHeader>

    <div class="p-findings__body">
      <PEmptyTorii
        v-if="!findings.loading && !findings.items.length"
        title="No findings yet"
        :hint="
          targets.items.length
            ? 'Findings appear here as scans match signatures, or record one by hand.'
            : 'Add a target to this vault, then scan it or record a finding by hand.'
        "
      >
        <template #action>
          <PButton v-if="targets.items.length" variant="accent" @click="ui.open('scan')">
            <template #icon><PIcon name="scan" :size="12" /></template>
            Start a scan
          </PButton>

          <PButton v-else variant="accent" :disabled="!vaults.active" @click="ui.open('target')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            Add a target first
          </PButton>
        </template>
      </PEmptyTorii>

      <PEmptyTorii
        v-else-if="!findings.loading && !filtered.length"
        title="Nothing matches these filters"
        hint="Widen the severity or status filter to see more findings."
      />

      <PFindingsTable
        v-else
        :findings="filtered"
        :active-id="findings.inspectedId"
        @select="inspect"
      />
    </div>
  </PMainPanel>

  <PFindingInspector />
</template>

<style scoped>
.p-findings__body {
  flex: 1;
  overflow-y: auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
</style>
