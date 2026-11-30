<script setup lang="ts">
/**
 * Findings: severity and status filters in the sidebar, the vault's
 * findings (most severe first) with search, and the inspector docked on
 * the right. Ctrl/Shift+click selects findings for bulk status or
 * severity changes. Export downloads the findings currently shown as JSON.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PFindingInspector from '@/components/findings/PFindingInspector.vue'
import PFindingsBulkBar from '@/components/findings/PFindingsBulkBar.vue'
import PFindingDuplicates from '@/components/findings/PFindingDuplicates.vue'
import PFindingImport from '@/components/findings/PFindingImport.vue'
import PFindingExportReview from '@/components/findings/PFindingExportReview.vue'
import type { FindingExportFormat } from '@/utils/findingExport'
import { useFindingTransfer } from '@/composables/useFindingTransfer'
import { findingsApi } from '@/api/resources'
import type { DuplicateGroup } from '@/api/types'
import PFindingsHeader from '@/components/findings/PFindingsHeader.vue'
import PFindingsTable from '@/components/findings/PFindingsTable.vue'
import PFilterGroup from '@/components/molecules/PFilterGroup.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { useFindingsStore } from '@/stores/findings'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import type { Finding, FindingStatus, Severity } from '@/types'
import { clicked, emptySelection, visibleOnly, type SelectionState } from '@/utils/findingSelection'
import { searchFindings } from '@/utils/findingView'
import { ALL, assigneeCounts, assigneeNames, assigneeOptions, matchesAssignee } from '@/utils/findingAssignees'
import { titledItem } from '@/utils/agent/contextParts'

const SEV_OPTIONS = ['all', 'critical', 'high', 'medium', 'low', 'info'] as const

const STATUS_OPTIONS = ['all', 'suspected', 'new', 'reopened', 'triaging', 'validated', 'reported', 'accepted', 'resolved', 'duplicate', 'false_positive', 'wont_fix'] as const

const findings = useFindingsStore()
const targets = useTargetsStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const picked = ref<SelectionState>(emptySelection())
const duplicateGroups = ref<DuplicateGroup[]>([])
const duplicatesOpen = ref<boolean>(false)
const importOpen = ref<boolean>(false)
const exportChoice = ref<{ format: FindingExportFormat; reveal: boolean } | null>(null)
const transfer = useFindingTransfer(() => ({ severity: sev.value, status: status.value, assignee: assignee.value, search: query.value }))

/**
 * Duplicate candidates of the vault, refreshed whenever the findings
 * change.
 */
async function loadDuplicates(): Promise<void> {
  const vaultId = vaults.activeId

  duplicateGroups.value = vaultId === null ? [] : await findingsApi.duplicates(vaultId).catch(() => [])
}

watch(() => findings.items.map((item) => `${item.id}:${item.updated_at?.getTime() ?? 0}:${item.is_duplicate}`).join(','), () => void loadDuplicates(), { immediate: true })
const bulkBusy = ref<boolean>(false)

/**
 * Apply one status, severity or assignee to every selected finding that is still
 * shown, in one request.
 */
async function bulk(change: { status?: FindingStatus; severity?: Severity; assignee?: string | null }): Promise<void> {
  const ids = [...visibleOnly(picked.value, filtered.value.map((item) => item.id)).ids]

  if (!ids.length) {
    return
  }

  bulkBusy.value = true

  try {
    const updated = await findings.batch(ids, change)

    ui.notify(`Updated ${updated} ${updated === 1 ? 'finding' : 'findings'}`)
    picked.value = emptySelection()
  } catch (error) {
    ui.fail(error)
  } finally {
    bulkBusy.value = false
  }
}

const sev = ref<string>('all')
const status = ref<string>('all')
const query = ref<string>('')
const assignee = ref<string>(ALL)

const names = computed<string[]>(() => assigneeNames(findings.items))
const assigneeKeys = computed<string[]>(() => assigneeOptions(findings.items))
const assigneeTally = computed(() => assigneeCounts(findings.items, assigneeKeys.value))

const filtered = computed<Finding[]>(() =>
  searchFindings(findings.items, query.value).filter((finding) =>
    (sev.value === 'all' || finding.severity.toLowerCase() === sev.value)
    && (status.value === 'all' || finding.status.toLowerCase() === status.value)
    && matchesAssignee(finding, assignee.value)),
)

function countBy(field: 'severity' | 'status', keys: readonly string[]): Record<string, number> {
  const counts: Record<string, number> = {}

  for (const key of keys) {
    counts[key] = key === 'all' ? findings.items.length : findings.items.filter((finding) => finding[field].toLowerCase() === key).length
  }

  return counts
}

const sevCounts = computed(() => countBy('severity', SEV_OPTIONS))

useContextPart('findings', () => {
  const inspected = findings.inspected

  return {
    open:    inspected ? [{ kind: 'finding', id: inspected.id }] : [],
    visible: { items: filtered.value.slice(0, 50).map((item) => titledItem('finding', item.id, item.title, { severity: item.severity, status: item.status })), total: filtered.value.length },
    filters: { severity: sev.value === 'all' ? null : sev.value, status: status.value === 'all' ? null : status.value, search: query.value.trim() || null, assignee: assignee.value === ALL ? null : assignee.value },
    state:   inspected ? { severity: inspected.severity, status: inspected.status } : {},
  }
})
const statusCounts = computed(() => countBy('status', STATUS_OPTIONS))

function record(): void {
  ui.open(targets.items.length ? 'finding' : 'target')
}
</script>

<template>
  <PSecondaryNav title="Filters" :footer="`${filtered.length} of ${findings.items.length} findings`">
    <PFilterGroup v-model="sev" label="Severity" :options="SEV_OPTIONS" :counts="sevCounts">
      <template #option="{ value }">
        <span v-if="value === 'all'">All</span>
        <PSeverityBadge v-else :level="value as Lowercase<Severity>" variant="dot" />
      </template>
    </PFilterGroup>

    <PFilterGroup v-model="status" label="Status" :options="STATUS_OPTIONS" :counts="statusCounts" />

    <PFilterGroup v-if="names.length" v-model="assignee" label="Assignee" :options="assigneeKeys" :counts="assigneeTally">
      <template #option="{ value }">
        <span>{{ value === 'all' ? 'All' : value === 'unassigned' ? 'Unassigned' : value }}</span>
      </template>
    </PFilterGroup>
  </PSecondaryNav>

  <PMainPanel>
    <div class="p-findings p-page">
      <div class="p-page__head p-page__head--rule">
        <PFindingsHeader
          v-model:query="query"
          :vault-name="vaults.active?.name ?? 'No vault'"
          :all="findings.items"
          :shown="filtered.length"
          :can-record="Boolean(vaults.active)"
          :duplicates="duplicateGroups.length"
          @duplicates="duplicatesOpen = true"
          :can-reveal="transfer.canReveal.value"
          :exporting="transfer.busy.value"
          @menu="transfer.loadPolicy()"
          @export="(format, reveal) => (exportChoice = { format, reveal })"
          @import="importOpen = true"
          @record="record"
        />
      </div>

      <div class="p-page__body">
        <div v-if="findings.loading && !findings.items.length" class="p-findings__loading" role="status" aria-busy="true" aria-label="Loading">
          <span v-for="index in 5" :key="index" class="phantom-skeleton" aria-hidden="true" />
        </div>

        <PEmptyTorii
          v-else-if="!findings.items.length"
          title="No findings yet"
          :hint="targets.items.length
            ? 'Findings appear here as scans match signatures, or record one by hand.'
            : 'Add a target to this vault, then scan it or record a finding by hand.'"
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
          v-else-if="!filtered.length"
          title="Nothing matches"
          hint="Clear the search or widen the severity, status and assignee filters."
        />

        <div v-else class="p-findings__card">
          <PFindingsBulkBar v-if="picked.ids.size" :count="picked.ids.size" :busy="bulkBusy" :names="names" @assign="(name) => bulk({ assignee: name })" @status="(value) => bulk({ status: value })" @severity="(value) => bulk({ severity: value })" @clear="picked = emptySelection()" />
          <PFindingsTable
            :findings="filtered"
            :active-id="findings.inspectedId"
            :selected="picked.ids"
            @select="(finding) => findings.inspect(finding.id)"
            @pick="(finding, order, shift) => (picked = clicked(picked, finding.id, order, shift))"
          />
        </div>
      </div>
    </div>
  </PMainPanel>

  <PFindingInspector />
  <PFindingExportReview
    v-if="exportChoice"
    :open="exportChoice !== null"
    :format="exportChoice.format"
    :reveal="exportChoice.reveal"
    :filters="{ severity: sev, status, assignee, search: query }"
    @update:open="(value) => !value && (exportChoice = null)"
    @confirm="(format, reveal) => transfer.exportAs(format, reveal)"
  />
  <PFindingImport v-model:open="importOpen" :run="transfer.importText" @done="(created) => { ui.notify(`Imported ${created} ${created === 1 ? 'finding' : 'findings'}`); findings.load() }" />
  <PFindingDuplicates v-model:open="duplicatesOpen" :groups="duplicateGroups" @changed="loadDuplicates" />
</template>

<style scoped>
.p-findings {
  --page-width: 1240px;
  min-width: 0;
}

.p-findings__card {
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 var(--sheen);
  overflow: clip;
}

.p-findings__loading {
  display: grid;
  gap: 8px;
}

.p-findings__loading span {
  height: 54px;
  border-radius: var(--r-3);
}
</style>
