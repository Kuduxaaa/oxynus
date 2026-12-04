<script setup lang="ts">
/**
 * The Reports page with no report open: what Report Studio does, and the
 * templates as cards (their sections listed, required ones marked) to
 * start a report from.
 */

import { computed } from 'vue'
import type { ReportTemplate, ReportTemplateName } from '@/api/reportTypes'
import { useFindingsStore } from '@/stores/findings'
import { useReportsStore } from '@/stores/reports'
import { metaLabel } from '@/utils/reports/details'

const emit = defineEmits<{ start: [template: ReportTemplateName] }>()

const reports = useReportsStore()
const findings = useFindingsStore()

const hasReports = computed<boolean>(() => reports.reports.length > 0)

function required(template: ReportTemplate): string {
  return template.required_meta.map(metaLabel).join(', ')
}
</script>

<template>
  <div class="p-reports-empty">
    <h1>{{ hasReports ? 'Open a report' : 'Report Studio' }}</h1>
    <p>
      Build a report from the research itself: choose a template and the findings to include. Findings, requests and notes
      stay linked, so fixing a finding fixes every draft that shows it. Validate, review, then export Markdown, HTML or PDF
      with credentials masked.
    </p>

    <p v-if="!findings.items.length && !findings.loading" class="p-reports-empty__hint">
      This vault has no findings yet. A report can start empty and take findings later, but most begin from a few.
    </p>

    <div class="p-reports-empty__grid">
      <button v-for="template in reports.templates" :key="template.name" type="button" class="p-reports-empty__card" @click="emit('start', template.name)">
        <strong>{{ template.title }}</strong>
        <span class="p-reports-empty__desc">{{ template.description }}</span>

        <ol class="p-reports-empty__sections" :aria-label="`${template.title} sections`">
          <li v-for="section in template.sections" :key="section.kind + section.title" :class="{ 'is-required': section.required, 'is-excluded': !section.included }">
            {{ section.title }}
          </li>
        </ol>

        <span class="p-reports-empty__meta">Needs {{ required(template) }}</span>
      </button>

      <p v-if="!reports.templates.length" class="p-reports-empty__hint">Loading templates…</p>
    </div>
  </div>
</template>

<style scoped>
.p-reports-empty {
  flex: 1;
  min-height: 0;
  overflow: auto;
  width: 100%;
  max-width: 860px;
  margin: 0 auto;
  padding: 72px 40px;
  animation: p-reports-in var(--dur-slow) var(--ease-out);
}

.p-reports-empty h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.025em;
}

.p-reports-empty > p {
  margin: 10px 0 0;
  max-width: 600px;
  font-size: 14px;
  line-height: 1.65;
  color: var(--fg-subtle);
}

.p-reports-empty .p-reports-empty__hint {
  margin-top: 14px;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-reports-empty__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 10px;
  margin-top: 32px;
}

.p-reports-empty__card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 16px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line), inset 0 1px 0 var(--sheen);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-reports-empty__card:hover {
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-reports-empty__card:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-reports-empty__card strong {
  font-size: 13.5px;
  color: var(--fg);
}

.p-reports-empty__desc {
  font-size: 12px;
  line-height: 1.5;
  color: var(--fg-faint);
}

.p-reports-empty__sections {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
}

.p-reports-empty__sections li {
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--fg-subtle);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-reports-empty__sections li.is-required {
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-reports-empty__sections li.is-excluded {
  color: var(--fg-faint);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  text-decoration: line-through;
  text-decoration-color: var(--line-strong);
}

.p-reports-empty__meta {
  margin-top: auto;
  padding-top: 6px;
  font-size: 11.5px;
  color: var(--fg-faint);
}

@keyframes p-reports-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}

@media (max-width: 639.98px) {
  .p-reports-empty {
    padding-left: 14px;
    padding-right: 14px;
  }
}
</style>
