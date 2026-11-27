<script setup lang="ts">
/**
 * One report in the sidebar: title (search words highlighted), template,
 * finding count, open comments, a lock when final, and the last change
 * (the exact time on hover). Click or Enter opens it.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PHighlightText from '@/components/notes/PHighlightText.vue'
import type { ReportSummary } from '@/api/reportTypes'
import { TEMPLATE_LABELS } from '@/utils/reports/kinds'
import { fmtRel } from '@/utils/time'

interface Props {
  report: ReportSummary
  active: boolean
  query:  string
}

const props = defineProps<Props>()

const emit = defineEmits<{ open: [] }>()

const changed = computed<string>(() => props.report.updated_at ?? props.report.created_at ?? '')
const findings = computed<string>(() => `${props.report.finding_count} ${props.report.finding_count === 1 ? 'finding' : 'findings'}`)
</script>

<template>
  <button
    type="button"
    class="p-nav-row p-report-row"
    :class="{ 'is-active': active }"
    :aria-current="active ? 'true' : undefined"
    @click="emit('open')"
  >
    <span class="p-report-row__title">
      <PIcon v-if="report.locked" name="lock" :size="11" />
      <span><PHighlightText :text="report.title" :query="query" /></span>
      <em v-if="report.actor === 'agent'" class="p-report-row__badge" title="Last changed by an AI agent">Agent</em>
    </span>

    <span class="p-report-row__meta">
      <span>{{ TEMPLATE_LABELS[report.template] }}</span>
      <span aria-hidden="true">·</span>
      <span>{{ findings }}</span>
      <span v-if="report.open_comments" class="p-report-row__comments" :title="`${report.open_comments} open comments`">
        <PIcon name="comment" :size="11" />{{ report.open_comments }}
      </span>
      <time v-if="changed" :datetime="changed" :title="new Date(changed).toLocaleString()">{{ fmtRel(new Date(changed)) }}</time>
    </span>
  </button>
</template>

<style scoped>
.p-report-row {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 8px 10px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-report-row:hover {
  background: var(--hover);
}

.p-report-row.is-active,
.p-report-row.is-active:hover {
  background: var(--selected);
}

.p-report-row:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-report-row__title {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--fg);
}

.p-report-row__title > span {
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.p-report-row__title :deep(svg) {
  flex-shrink: 0;
  color: var(--ok);
}

.p-report-row__badge {
  flex-shrink: 0;
  margin-left: auto;
  padding: 0 6px;
  border-radius: 999px;
  font-size: 10px;
  font-style: normal;
  font-weight: 600;
  color: var(--fg-subtle);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-report-row__meta {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  font-size: 11.5px;
  color: var(--fg-faint);
  white-space: nowrap;
}

.p-report-row__meta time {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
}

.p-report-row__comments {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--warn);
}
</style>
