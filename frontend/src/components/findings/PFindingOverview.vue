<script setup lang="ts">
/**
 * Overview of a finding: triage (severity and status, saved on change),
 * a reserved area for research annotations (tags and note), the
 * description, where it was found and what detected it.
 */

import PCodeBlock from '@/components/atoms/PCodeBlock.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import type { FindingInspectorState } from '@/composables/useFindingInspector'
import type { Finding } from '@/types'
import { SEVERITY_OPTIONS, STATUS_OPTIONS } from '@/utils/findingView'
import { maskUrl } from '@/utils/secrets'

interface Props {
  finding: Finding
  state:   FindingInspectorState
}

defineProps<Props>()
</script>

<template>
  <div class="p-finding-overview">
    <section class="p-finding-overview__triage">
      <label>
        <span>Severity</span>
        <PSelect :model-value="finding.severity" :options="SEVERITY_OPTIONS" :disabled="state.busy.value" size="sm" @update:model-value="state.setSeverity" />
      </label>

      <label>
        <span>Status</span>
        <PSelect :model-value="finding.status" :options="STATUS_OPTIONS" :disabled="state.busy.value" size="sm" @update:model-value="state.setStatus" />
      </label>
    </section>

    <section v-if="$slots.annotations" class="p-finding-overview__annotations" data-region="finding-annotations">
      <slot name="annotations" :finding="finding" />
    </section>

    <section>
      <h3>Description</h3>
      <p v-if="finding.description" class="p-finding-overview__prose">{{ finding.description }}</p>
      <p v-else class="p-finding-overview__muted">No description recorded.</p>
    </section>

    <section v-if="finding.affected_url || finding.affected_parameter">
      <h3>Where</h3>
      <PCodeBlock v-if="finding.affected_url">{{ maskUrl(finding.affected_url) }}</PCodeBlock>
      <p v-if="finding.affected_parameter" class="p-finding-overview__param">
        Parameter <code>{{ finding.affected_parameter }}</code>
      </p>
    </section>

    <section>
      <h3>Detected by</h3>
      <div class="p-finding-overview__source">
        <PIcon name="signature" :size="14" />
        <span class="p-finding-overview__sig">{{ finding.signature_id ?? 'Recorded manually' }}</span>
        <span class="p-finding-overview__spacer" />
        <button v-if="finding.scan_id !== null" type="button" @click="state.viewScan">Scan #{{ finding.scan_id }} <PIcon name="arrow-right" :size="10" /></button>
        <button v-if="finding.signature_pk !== null" type="button" @click="state.viewSignature">Signature <PIcon name="arrow-right" :size="10" /></button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.p-finding-overview {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.p-finding-overview h3 {
  margin: 0 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-finding-overview__triage {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.p-finding-overview__triage label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-subtle);
}

.p-finding-overview__annotations {
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-finding-overview__prose {
  margin: 0;
  font-size: 13px;
  line-height: 1.65;
  color: var(--fg-muted);
  white-space: pre-wrap;
  text-wrap: pretty;
}

.p-finding-overview__muted {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-finding-overview__param {
  margin: 8px 0 0;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-finding-overview__param code {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-finding-overview__source {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-subtle);
}

.p-finding-overview__sig {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-finding-overview__spacer {
  flex: 1;
}

.p-finding-overview__source button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 26px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-finding-overview__source button:hover {
  color: var(--fg);
  background: var(--hover);
}
</style>
