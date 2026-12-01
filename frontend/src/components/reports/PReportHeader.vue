<script setup lang="ts">
/**
 * Top of the open report: the title written in place (Enter or leaving
 * the field saves, Escape reverts), template and review status with the
 * next move, Edit / Preview, the Technical / Executive view, validation
 * at a glance, export, snapshots, drafting with the agent (a review-first
 * request in the composer), delete, and the side panel toggle.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { Report, ReportView } from '@/api/reportTypes'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { useReportReviewStore } from '@/stores/reportReview'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'
import { draftReportDraft } from '@/utils/agent/researchTasks'
import { TEMPLATE_LABELS, VIEW_OPTIONS, type PanelTab } from '@/utils/reports/kinds'
import type { IssueTarget } from '@/utils/reports/validation'
import PReportConfirm from './PReportConfirm.vue'
import PReportExport from './PReportExport.vue'
import PReportStatus from './PReportStatus.vue'

interface Props {
  report: Report
  view:   ReportView
  panel:  boolean
  flush:  () => Promise<void>
}

const props = defineProps<Props>()

const agent = useAttachToAgent()

const mode = defineModel<'edit' | 'preview'>('mode', { required: true })

const emit = defineEmits<{ view: [view: ReportView]; panel: [tab: PanelTab | null]; snapshots: []; go: [target: IssueTarget] }>()

const reports = useReportsStore()
const review = useReportReviewStore()
const ui = useUiStore()

const title = ref<string>(props.report.title)
const deleting = ref<boolean>(false)

const MODES = [{ value: 'edit' as const, label: 'Edit' }, { value: 'preview' as const, label: 'Preview' }]

const check = computed(() => {
  const result = review.validation

  if (!result) {
    return { tone: 'idle', label: review.validating ? 'Checking…' : 'Validate' }
  }

  if (result.errors.length) {
    return { tone: 'error', label: `${result.errors.length} ${result.errors.length === 1 ? 'error' : 'errors'}` }
  }

  return result.warnings.length ? { tone: 'warning', label: `${result.warnings.length} ${result.warnings.length === 1 ? 'warning' : 'warnings'}` } : { tone: 'ok', label: 'Ready' }
})

watch(() => props.report.title, (next) => (title.value = next))

function saveTitle(): void {
  const next = title.value.trim()

  if (!next || next === props.report.title || props.report.locked) {
    title.value = props.report.title

    return
  }

  reports.update({ title: next }).catch((failure) => {
    title.value = props.report.title
    ui.fail(failure)
  })
}

function revert(event: KeyboardEvent): void {
  title.value = props.report.title
  ;(event.target as HTMLInputElement).blur()
}

function validate(): void {
  void review.validate()
  emit('panel', 'validation')
}

async function remove(): Promise<void> {
  deleting.value = false

  try {
    await reports.remove(props.report.id)
    ui.notify('Report deleted')
  } catch (failure) {
    ui.fail(failure)
  }
}
</script>

<template>
  <header class="p-report-head">
    <div class="p-report-head__id">
      <input
        v-model="title"
        class="p-report-head__title"
        type="text"
        maxlength="200"
        aria-label="Report title"
        :readonly="report.locked"
        @keydown.enter.prevent="($event.target as HTMLInputElement).blur()"
        @keydown.esc.prevent="revert"
        @blur="saveTitle"
      />
      <span class="p-report-head__template">{{ TEMPLATE_LABELS[report.template] }}</span>
      <PReportStatus :report="report" :flush="flush" @go="(target) => emit('go', target)" />
    </div>

    <div class="p-report-head__tools">
      <PSegmented v-model="mode" :options="MODES" label="Edit or preview" />
      <PSegmented :model-value="view" :options="VIEW_OPTIONS" label="View" @update:model-value="(next) => emit('view', next)" />

      <button type="button" class="p-report-head__check" :class="`is-${check.tone}`" :aria-busy="review.validating" title="Validate the report" @click="validate">
        <span class="p-report-head__mark" />
        {{ check.label }}
      </button>

      <PReportExport :report="report" :view="view" :flush="flush" @go="(target) => emit('go', target)" />

      <button type="button" class="p-report-head__icon" :aria-label="`Snapshots (${report.snapshot_count})`" title="Snapshots" @click="emit('snapshots')">
        <PIcon name="clock" :size="14" />
        <span v-if="report.snapshot_count">{{ report.snapshot_count }}</span>
      </button>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-report-head__icon" aria-label="More actions" title="More">
            <PIcon name="more" :size="14" />
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" :side-offset="6" class="w-52">
          <DropdownMenuItem @select="agent.start(draftReportDraft(report))">Draft with agent</DropdownMenuItem>
          <DropdownMenuItem @select="emit('panel', 'details')">Details and branding</DropdownMenuItem>
          <DropdownMenuItem @select="emit('panel', 'comments')">Comments</DropdownMenuItem>
          <DropdownMenuItem variant="destructive" @select="deleting = true">Delete report…</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <button type="button" class="p-report-head__icon" :class="{ 'is-on': panel }" :aria-pressed="panel" aria-label="Side panel" title="Validation, comments, details" @click="emit('panel', panel ? null : 'validation')">
        <PIcon name="inspector" :size="14" />
      </button>
    </div>

    <PReportConfirm
      v-model:open="deleting"
      :title="`Delete “${report.title}”?`"
      :description="`Its ${report.section_count} sections, comments and ${report.snapshot_count} snapshots are deleted too. Findings, requests and notes are not touched.`"
    >
      <template #actions>
        <PButton variant="ghost" size="md" @click="deleting = false">Keep</PButton>
        <button type="button" class="p-report-head__danger" @click="remove">Delete report</button>
      </template>
    </PReportConfirm>
  </header>
</template>

<style scoped src="./report-header.css"></style>
