<script setup lang="ts">
/**
 * Where the report is in review, and the next move: Submit for review
 * (draft), Finalize or Back to draft (in review), Reopen (final).
 *
 * Finalizing validates first and always confirms: it locks the report
 * and stores a final snapshot. With blocking errors the dialog lists
 * them; "Finalize anyway" needs a second, explicit click.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import { ApiError } from '@/api/http'
import type { Report, ReportIssue, ReportStatus } from '@/api/reportTypes'
import { useReportReviewStore } from '@/stores/reportReview'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'
import { STATUS_LABELS } from '@/utils/reports/kinds'
import { refusalErrors, type IssueTarget } from '@/utils/reports/validation'
import PReportConfirm from './PReportConfirm.vue'

interface Props {
  report: Report
  flush:  () => Promise<void>
}

const props = defineProps<Props>()

const emit = defineEmits<{ go: [target: IssueTarget] }>()

const reports = useReportsStore()
const review = useReportReviewStore()
const ui = useUiStore()

const busy = ref<boolean>(false)
const confirming = ref<boolean>(false)
const errors = ref<ReportIssue[]>([])
const insisting = ref<boolean>(false)

const nextSnapshot = computed<number>(() => props.report.snapshot_count + 1)

async function move(status: ReportStatus, force = false): Promise<void> {
  busy.value = true

  try {
    await props.flush()
    const report = await reports.setStatus(status, force)

    confirming.value = false
    ui.notify(status === 'final' ? `Finalized and locked; snapshot ${report.snapshot_count} stored` : status === 'in_review' ? 'Submitted for review' : 'Reopened as a draft')
  } catch (failure) {
    const refused = failure instanceof ApiError && failure.status === 409 ? refusalErrors(failure.details) : null

    if (refused) {
      errors.value = refused
      insisting.value = false
      confirming.value = true
    } else {
      ui.fail(failure)
    }
  } finally {
    busy.value = false
  }
}

async function finalize(): Promise<void> {
  busy.value = true
  await props.flush().catch(() => undefined)

  const result = await review.validate()

  busy.value = false
  errors.value = result?.errors ?? []
  insisting.value = false
  confirming.value = true
}
</script>

<template>
  <div class="p-report-status">
    <span class="p-report-status__pill" :class="`is-${report.status}`">
      <span class="p-report-status__dot" />
      {{ STATUS_LABELS[report.status] }}
    </span>

    <PButton v-if="report.status === 'draft'" variant="secondary" :disabled="busy" @click="move('in_review')">Submit for review</PButton>

    <template v-else-if="report.status === 'in_review'">
      <PButton variant="ghost" :disabled="busy" @click="move('draft')">Back to draft</PButton>
      <PButton variant="primary" :disabled="busy" @click="finalize">Finalize…</PButton>
    </template>

    <PButton v-else variant="secondary" :disabled="busy" @click="move('draft')">Reopen</PButton>

    <PReportConfirm
      v-model:open="confirming"
      :title="errors.length ? `${errors.length} blocking ${errors.length === 1 ? 'problem' : 'problems'}` : 'Finalize this report?'"
      :description="errors.length
        ? 'A final report should not carry these. Fix them first, or finalize anyway: the snapshot records the report as it is.'
        : `The report is locked until it is reopened, and snapshot ${nextSnapshot} keeps this exact version.`"
      :issues="errors"
      @go="(target) => emit('go', target)"
    >
      <template #actions>
        <template v-if="errors.length">
          <PButton v-if="!insisting" variant="ghost" size="md" @click="insisting = true">Finalize anyway…</PButton>
          <PButton v-else variant="ghost" size="md" class="p-report-status__danger" :disabled="busy" @click="move('final', true)">
            Finalize with {{ errors.length }} {{ errors.length === 1 ? 'error' : 'errors' }}
          </PButton>
          <PButton variant="primary" size="md" @click="confirming = false">Fix first</PButton>
        </template>

        <template v-else>
          <PButton variant="ghost" size="md" @click="confirming = false">Cancel</PButton>
          <PButton variant="accent" size="md" :disabled="busy" @click="move('final')">Finalize and lock</PButton>
        </template>
      </template>
    </PReportConfirm>
  </div>
</template>

<style scoped>
.p-report-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.p-report-status__pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 22px;
  padding: 0 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--fg-muted);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-report-status__dot {
  width: 6px;
  height: 6px;
  border-radius: 2px;
  background: var(--fg-faint);
}

.p-report-status__pill.is-in_review {
  color: var(--warn);
}

.p-report-status__pill.is-in_review .p-report-status__dot {
  background: var(--warn);
}

.p-report-status__pill.is-final {
  color: var(--ok);
}

.p-report-status__pill.is-final .p-report-status__dot {
  background: var(--ok);
}

.p-report-status__danger {
  color: var(--err) !important;
}
</style>
