<script setup lang="ts">
/**
 * A target's findings as rows (severity, title, status, signature, age).
 * A row opens the finding inspector; right click opens its menu
 * (`PFindingRowMenu`). `limit` shows only the newest rows with a link to
 * the full list.
 */

import { computed } from 'vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PStatusPill from '@/components/atoms/PStatusPill.vue'
import PFindingRowMenu from '@/components/findings/PFindingRowMenu.vue'
import type { Finding } from '@/types'
import { fmtRel } from '@/utils/time'

interface Props {
  findings: Finding[]
  limit?:   number
}

const props = withDefaults(defineProps<Props>(), {
  limit: 0,
})

const emit = defineEmits<{
  inspect: [id: number]
  all:     []
}>()

const shown = computed<Finding[]>(() => (props.limit ? props.findings.slice(0, props.limit) : props.findings))
const hidden = computed<number>(() => props.findings.length - shown.value.length)
</script>

<template>
  <PEmptyTorii v-if="!findings.length" title="No findings yet" hint="Run a scan against this target to surface vulnerabilities." />

  <div v-else class="p-target-findings">
    <div class="p-target-findings__head" aria-hidden="true">
      <span>Severity</span>
      <span>Title</span>
      <span>Status</span>
      <span>Signature</span>
      <span class="is-right">Created</span>
    </div>

    <TransitionGroup tag="ol" name="p-target-row">
      <li v-for="finding in shown" :key="finding.id">
        <PFindingRowMenu v-slot="{ onKey }" :finding="finding" :height="40" @open="emit('inspect', finding.id)">
          <button type="button" class="p-target-findings__row" @click="emit('inspect', finding.id)" @keydown="onKey">
            <span><PSeverityBadge :level="finding.severity" /></span>
            <span class="p-target-findings__title">{{ finding.title }}</span>
            <span><PStatusPill :status="finding.status" /></span>
            <span class="p-target-findings__mono">{{ finding.signature_id ?? '—' }}</span>
            <span class="p-target-findings__age">{{ fmtRel(finding.created_at) }}</span>
          </button>
        </PFindingRowMenu>
      </li>
    </TransitionGroup>

    <button v-if="hidden > 0" type="button" class="p-target-findings__more" @click="emit('all')">
      Show all {{ findings.length.toLocaleString() }} findings
    </button>
  </div>
</template>

<style scoped>
.p-target-findings {
  margin: 0 -8px;
}

.p-target-findings__head,
.p-target-findings__row {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr) 120px 160px 90px;
  align-items: center;
  gap: 12px;
  padding: 0 8px;
}

.p-target-findings__head {
  height: 30px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.is-right {
  text-align: right;
}

.p-target-findings ol {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-target-findings__row {
  width: 100%;
  min-height: 40px;
  border-radius: var(--r-2);
  text-align: left;
  font-size: 13px;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-target-findings__row:hover {
  background: var(--hover);
}

.p-target-findings__title {
  color: var(--fg);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-target-findings__mono {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-target-findings__age {
  font-size: 12px;
  text-align: right;
  color: var(--fg-faint);
}

.p-target-findings__more {
  margin: 8px 8px 0;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg-subtle);
  transition: color var(--dur-fast) var(--ease);
}

.p-target-findings__more:hover {
  color: var(--fg);
}

.p-target-row-enter-active {
  transition: opacity var(--dur) var(--ease);
}

.p-target-row-enter-from {
  opacity: 0;
}

@media (max-width: 639.98px) {
  .p-target-findings {
    overflow-x: auto;
  }

  .p-target-findings__head,
  .p-target-findings__row {
    min-width: 520px;
  }
}
</style>
