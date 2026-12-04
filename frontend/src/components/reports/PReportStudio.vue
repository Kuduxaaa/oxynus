<script setup lang="ts">
/**
 * The open report: header (title, status and review, view, validation,
 * export, snapshots), the section outline on the left, the section being
 * written in the middle (or the rendered preview), and the side panel
 * (validation, comments, details) on the right. A final report is shown
 * read-only under a banner that offers to reopen it. `?section=` opens a
 * section (an agent's `ui_open` of a report section).
 */

import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useLocalStorage } from '@vueuse/core'
import type { Report, ReportView, SectionKind } from '@/api/reportTypes'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { useReportReviewStore } from '@/stores/reportReview'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'
import type { PanelTab } from '@/utils/reports/kinds'
import { issuesBySection, type IssueTarget } from '@/utils/reports/validation'
import PReportHeader from './PReportHeader.vue'
import PReportLockBanner from './PReportLockBanner.vue'
import PReportOutline from './PReportOutline.vue'
import PReportPanel from './PReportPanel.vue'
import PReportPreview from './PReportPreview.vue'
import PReportSection from './PReportSection.vue'
import PReportSnapshots from './PReportSnapshots.vue'

interface Props {
  report: Report
}

const props = defineProps<Props>()

const reports = useReportsStore()
const review = useReportReviewStore()
const ui = useUiStore()
const route = useRoute()

const requested = (): number | null => {
  const id = Number(route.query.section)

  return props.report.sections.some((item) => item.id === id) ? id : null
}

const selectedId = ref<number | null>(requested() ?? props.report.sections[0]?.id ?? null)
const mode = ref<'edit' | 'preview'>('edit')
const view = ref<ReportView>(props.report.audience)
const snapshotsOpen = ref<boolean>(false)
const editor = ref<InstanceType<typeof PReportSection> | null>(null)
const outline = ref<InstanceType<typeof PReportOutline> | null>(null)

const panel = useLocalStorage<boolean>('phantom.reports.panel', true)
const tab = useLocalStorage<PanelTab>('phantom.reports.tab', 'validation')

const section = computed(() => props.report.sections.find((item) => item.id === selectedId.value) ?? null)
const issues = computed(() => issuesBySection(review.validation))

useContextPart('reports.section', () => (section.value
  ? { open: [{ kind: 'report_section', id: section.value.id }], state: { section: section.value.kind, mode: mode.value } }
  : { state: { mode: mode.value } }))

watch(() => props.report.sections.map((item) => item.id).join(','), () => {
  if (!section.value) {
    selectedId.value = props.report.sections[0]?.id ?? null
  }
})

watch(() => route.query.section, () => {
  const id = requested()

  if (id !== null && id !== selectedId.value) {
    void flush().then(() => select(id))
  }
})

watch(() => props.report.audience, (audience) => (view.value = audience))

async function flush(): Promise<void> {
  await editor.value?.flush()
}

function select(id: number): void {
  selectedId.value = id
  mode.value = 'edit'
}

function setView(next: ReportView): void {
  view.value = next

  if (!props.report.locked && next !== props.report.audience) {
    reports.update({ audience: next }).catch(ui.fail)
  }
}

function openPanel(next: PanelTab): void {
  tab.value = next
  panel.value = true
}

/**
 * Follow a validation issue to where it is fixed.
 */
function go(target: IssueTarget): void {
  if (!target) {
    return
  }

  if (target.type === 'section') {
    select(target.id)
  } else if (target.type === 'details') {
    openPanel('details')
  } else if (target.type === 'comments') {
    openPanel('comments')
  } else {
    outline.value?.add(target.kind as SectionKind)
  }
}
</script>

<template>
  <div class="p-studio">
    <PReportHeader
      v-model:mode="mode"
      :report="report"
      :view="view"
      :panel="panel"
      :flush="flush"
      @view="setView"
      @panel="(next) => (next ? openPanel(next) : (panel = false))"
      @snapshots="snapshotsOpen = true"
      @go="go"
    />

    <PReportLockBanner v-if="report.locked" :report="report" />

    <div class="p-studio__body" :class="{ 'has-panel': panel }">
      <PReportOutline ref="outline" :report="report" :selected="mode === 'edit' ? selectedId : null" :issues="issues" :view="view" @select="select" />

      <PReportPreview v-if="mode === 'preview'" :report="report" :view="view" />

      <PReportSection v-else-if="section" ref="editor" :key="section.id" :report="report" :section="section" :issues="issues.get(section.id)" @go="go" />

      <div v-else class="p-studio__none">
        <p>This report has no sections yet.</p>
        <button type="button" @click="outline?.add('summary')">Add a summary</button>
      </div>

      <PReportPanel v-if="panel" v-model:tab="tab" :report="report" :section="mode === 'edit' ? section : null" @go="go" @close="panel = false" />
    </div>

    <PReportSnapshots v-model:open="snapshotsOpen" :report="report" :view="view" />
  </div>
</template>

<style scoped>
.p-studio {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-studio__body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
}

.p-studio__body.has-panel {
  grid-template-columns: 248px minmax(0, 1fr) auto;
}

.p-studio__none {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 13px;
  color: var(--fg-faint);
}

.p-studio__none p {
  margin: 0;
}

.p-studio__none button {
  font-weight: 600;
  color: var(--fg);
}

@media (max-width: 1180px) {
  .p-studio__body.has-panel {
    grid-template-columns: 220px minmax(0, 1fr) auto;
  }
}

@media (max-width: 899.98px) {
  .p-studio__body,
  .p-studio__body.has-panel {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
  }

  .p-studio__body > :first-child {
    max-height: 168px;
    overflow-y: auto;
    border-bottom: 1px solid var(--line-soft);
  }

  .p-studio__body.has-panel > :last-child {
    position: fixed;
    inset: 0 0 0 auto;
    z-index: 46;
    width: min(380px, 100vw);
    background: var(--surface);
    box-shadow: -24px 0 80px var(--shade-6);
  }
}
</style>
