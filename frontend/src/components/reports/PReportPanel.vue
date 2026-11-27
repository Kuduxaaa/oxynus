<script setup lang="ts">
/**
 * Side panel of the open report, in three tabs: Validation (errors and
 * warnings, each leading to its fix), Comments (on the open section, or
 * the whole report) and Details (who it is for, branding). Arrow keys
 * move between tabs.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Report, ReportSection } from '@/api/reportTypes'
import { useReportReviewStore } from '@/stores/reportReview'
import type { PanelTab } from '@/utils/reports/kinds'
import type { IssueTarget } from '@/utils/reports/validation'
import PReportComments from './PReportComments.vue'
import PReportDetails from './PReportDetails.vue'
import PReportValidation from './PReportValidation.vue'

interface Props {
  report:  Report
  section: ReportSection | null
}

defineProps<Props>()

const tab = defineModel<PanelTab>('tab', { required: true })

const emit = defineEmits<{ go: [target: IssueTarget]; close: [] }>()

const review = useReportReviewStore()

const open = computed<number>(() => review.comments.filter((comment) => !comment.resolved).length)

const TABS = computed(() => [
  { id: 'validation' as const, label: 'Validation', count: review.validation ? review.validation.errors.length || review.validation.warnings.length : 0, tone: review.validation?.errors.length ? 'error' : 'warning' },
  { id: 'comments' as const,   label: 'Comments',   count: open.value, tone: 'neutral' },
  { id: 'details' as const,    label: 'Details',    count: 0, tone: 'neutral' },
])

function move(delta: number): void {
  const ids = TABS.value.map((item) => item.id)

  tab.value = ids[(ids.indexOf(tab.value) + delta + ids.length) % ids.length]!
  document.getElementById(`p-report-tab-${tab.value}`)?.focus()
}
</script>

<template>
  <aside class="p-panel" aria-label="Review">
    <div class="p-panel__tabs" role="tablist" aria-label="Review" @keydown.right.prevent="move(1)" @keydown.left.prevent="move(-1)">
      <button
        v-for="item in TABS"
        :id="`p-report-tab-${item.id}`"
        :key="item.id"
        type="button"
        role="tab"
        :aria-selected="tab === item.id"
        :aria-controls="`p-report-pane-${item.id}`"
        :tabindex="tab === item.id ? 0 : -1"
        :class="{ 'is-on': tab === item.id }"
        @click="tab = item.id"
      >
        {{ item.label }}
        <span v-if="item.count" class="p-panel__count" :class="`is-${item.tone}`">{{ item.count }}</span>
      </button>

      <button type="button" class="p-panel__close" aria-label="Close panel" title="Close" @click="emit('close')">
        <PIcon name="close" :size="13" />
      </button>
    </div>

    <div :id="`p-report-pane-${tab}`" class="p-panel__pane" role="tabpanel" :aria-labelledby="`p-report-tab-${tab}`">
      <PReportValidation v-if="tab === 'validation'" :report="report" @go="(target) => emit('go', target)" />
      <PReportComments v-else-if="tab === 'comments'" :report="report" :section="section" />
      <PReportDetails v-else :report="report" />
    </div>
  </aside>
</template>

<style scoped>
.p-panel {
  min-height: 0;
  display: flex;
  flex-direction: column;
  box-shadow: inset 1px 0 0 var(--line-soft);
}

.p-panel__tabs {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 12px 10px 0 14px;
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-panel__tabs [role='tab'] {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 8px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-subtle);
}

.p-panel__tabs [role='tab']:hover {
  color: var(--fg);
}

.p-panel__tabs [role='tab'].is-on {
  color: var(--fg);
}

.p-panel__tabs [role='tab'].is-on::after {
  content: '';
  position: absolute;
  left: 8px;
  right: 8px;
  bottom: 0;
  height: 2px;
  border-radius: 2px;
  background: var(--fg);
}

.p-panel__tabs [role='tab']:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--focus);
  border-radius: var(--r-1);
}

.p-panel__count {
  min-width: 16px;
  padding: 0 4px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--fg-subtle);
  background: var(--active);
}

.p-panel__count.is-error {
  color: var(--err);
  background: var(--sev-critical-bg);
}

.p-panel__count.is-warning {
  color: var(--warn);
  background: var(--sev-medium-bg);
}

.p-panel__close {
  width: 26px;
  height: 26px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-left: auto;
  border-radius: var(--r-1);
  color: var(--fg-faint);
}

.p-panel__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-panel__pane {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 14px 32px;
}
</style>
