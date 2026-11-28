<script setup lang="ts">
/**
 * Reports sidebar: search (title, template, client, program, tester),
 * "+" for a new report, and the reports grouped by status (Draft, In
 * review, Final) with their template, finding count, open comments and
 * last change. Up/Down move between reports, Enter opens; the down
 * arrow in the search moves into the list. Each row has a right-click
 * menu; its exports (technical view) run here, so a refusal because of
 * blocking errors can offer "Export anyway".
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { useReportsStore } from '@/stores/reports'
import { groupReports } from '@/utils/reports/grouping'
import type { ReportSummary } from '@/api/reportTypes'
import { useReportExport, type ReportExportKind } from '@/composables/useReportExport'
import PReportConfirm from './PReportConfirm.vue'
import PReportRow from './PReportRow.vue'

const emit = defineEmits<{ new: [] }>()

const reports = useReportsStore()

const search = ref<string>('')
const list = ref<HTMLElement | null>(null)

const groups = computed(() => groupReports(reports.reports, search.value))
const shown = computed<number>(() => groups.value.reduce((total, group) => total + group.items.length, 0))
const footer = computed<string>(() => `${reports.reports.length} ${reports.reports.length === 1 ? 'report' : 'reports'}`)

const exporter = useReportExport()

const refused = computed<boolean>({
  get: () => exporter.refusal.value !== null,
  set: (open) => !open && (exporter.refusal.value = null),
})

function exportReport(report: ReportSummary, kind: ReportExportKind): void {
  void exporter.run(kind, { report, view: 'technical' })
}

async function anyway(): Promise<void> {
  const retry = exporter.refusal.value?.retry

  exporter.refusal.value = null
  await retry?.()
}

function focusFirst(): void {
  list.value?.querySelector<HTMLButtonElement>('button.p-nav-row')?.focus()
}
</script>

<template>
  <PSecondaryNav title="Reports" :footer="footer">
    <template #action>
      <button type="button" class="p-reports-side__new" aria-label="New report" title="New report" @click="emit('new')">
        <PIcon name="plus" :size="14" />
      </button>
    </template>

    <div class="p-reports-side">
      <div v-if="reports.reports.length" class="p-reports-side__search" @keydown.down.prevent="focusFirst">
        <PSearchInput v-model="search" placeholder="Search reports" />
      </div>

      <p v-if="reports.error && !reports.reports.length" class="p-reports-side__note is-error" role="alert">
        {{ reports.error }}
        <button type="button" @click="reports.load()">Retry</button>
      </p>

      <p v-else-if="!reports.loaded" class="p-reports-side__note">Loading…</p>

      <p v-else-if="!reports.reports.length" class="p-reports-side__note">
        No reports yet. Start one from a template and the findings you choose.
      </p>

      <p v-else-if="!shown" class="p-reports-side__note">
        No report matches “{{ search }}”.
        <button type="button" @click="search = ''">Clear search</button>
      </p>

      <div ref="list" class="p-reports-side__groups">
        <section v-for="group in groups" :key="group.status" class="p-reports-side__group" :aria-label="group.label">
          <h3>
            <span class="p-reports-side__dot" :class="`is-${group.status}`" />
            {{ group.label }}
            <span class="p-reports-side__count">{{ group.items.length }}</span>
          </h3>

          <ul>
            <li v-for="item in group.items" :key="item.id">
              <PReportRow :report="item" :active="reports.active?.id === item.id" :query="search" @open="reports.open(item.id)" @export="(kind) => exportReport(item, kind)" />
            </li>
          </ul>
        </section>
      </div>
    </div>

    <PReportConfirm
      v-model:open="refused"
      title="Export refused"
      description="The report has blocking problems. Open it to fix them, or export it as it is."
      :issues="exporter.refusal.value?.errors ?? []"
    >
      <template #actions>
        <PButton variant="ghost" size="md" @click="anyway">Export anyway</PButton>
        <PButton variant="primary" size="md" @click="refused = false">Close</PButton>
      </template>
    </PReportConfirm>
  </PSecondaryNav>
</template>

<style scoped>
.p-reports-side {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.p-reports-side__new {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 5px;
  color: var(--fg-subtle);
}

.p-reports-side__new:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-reports-side__search {
  padding: 0 4px;
}

.p-reports-side__note {
  margin: 0;
  padding: 6px 8px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}

.p-reports-side__note.is-error {
  color: var(--err);
}

.p-reports-side__note button {
  margin-left: 4px;
  font-weight: 600;
  color: var(--fg);
}

.p-reports-side__groups {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.p-reports-side__group h3 {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 4px;
  padding: 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-reports-side__dot {
  width: 6px;
  height: 6px;
  border-radius: 2px;
  background: var(--fg-faint);
}

.p-reports-side__dot.is-in_review {
  background: var(--warn);
}

.p-reports-side__dot.is-final {
  background: var(--ok);
}

.p-reports-side__count {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0;
}

.p-reports-side__group ul {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 0;
  padding: 0;
  list-style: none;
}
</style>
