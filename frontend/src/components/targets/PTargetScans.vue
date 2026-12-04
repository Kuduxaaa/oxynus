<script setup lang="ts">
/**
 * Scans run against a target, newest first. A row opens the scan console;
 * a failed scan shows its error on hover; right click opens its menu
 * (`PScanRowMenu`).
 */

import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PScanStatusPill from '@/components/molecules/PScanStatusPill.vue'
import PScanRowMenu from '@/components/scans/PScanRowMenu.vue'
import { formatDuration } from '@/composables/useTargetDetail'
import type { ScanRecord } from '@/types'
import { fmtRel } from '@/utils/time'

interface Props {
  scans: ScanRecord[]
}

defineProps<Props>()

const emit = defineEmits<{
  open: [id: number]
  scan: []
}>()
</script>

<template>
  <PEmptyTorii v-if="!scans.length" title="No scans yet" hint="Scans run against this target are listed here.">
    <template #action>
      <PButton variant="accent" @click="emit('scan')">
        <template #icon><PIcon name="scan" :size="12" /></template>
        Run scan
      </PButton>
    </template>
  </PEmptyTorii>

  <div v-else class="p-target-scans">
    <div class="p-target-scans__head" aria-hidden="true">
      <span>Scan</span>
      <span>Engines</span>
      <span>Status</span>
      <span>Duration</span>
      <span class="is-right">Findings</span>
      <span class="is-right">Started</span>
    </div>

    <ol>
      <li v-for="scan in scans" :key="scan.id">
        <PScanRowMenu v-slot="{ onKey }" :scan="scan" in-target @open="emit('open', scan.id)">
          <button type="button" class="p-target-scans__row" :title="scan.error_message ?? undefined" @click="emit('open', scan.id)" @keydown="onKey">
            <span class="p-target-scans__mono">#{{ scan.id }}</span>
            <span class="p-target-scans__engines">{{ scan.engines.length ? scan.engines.join(', ') : '—' }}</span>
            <span><PScanStatusPill :status="scan.status" /></span>
            <span class="p-target-scans__mono">{{ formatDuration(scan.duration_seconds) }}</span>
            <span class="p-target-scans__mono is-right" :class="{ 'has-findings': scan.findings_count > 0 }">{{ scan.findings_count }}</span>
            <span class="p-target-scans__age">{{ scan.started_at ? fmtRel(scan.started_at) : 'not started' }}</span>
          </button>
        </PScanRowMenu>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.p-target-scans {
  margin: 0 -8px;
}

.p-target-scans__head,
.p-target-scans__row {
  display: grid;
  grid-template-columns: 64px minmax(0, 1fr) 120px 90px 80px 110px;
  align-items: center;
  gap: 12px;
  padding: 0 8px;
}

.p-target-scans__head {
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

.p-target-scans ol {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-target-scans__row {
  width: 100%;
  min-height: 40px;
  border-radius: var(--r-2);
  text-align: left;
  font-size: 13px;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-target-scans__row:hover {
  background: var(--hover);
}

.p-target-scans__mono {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-target-scans__mono.has-findings {
  color: var(--sev-high);
}

.p-target-scans__engines {
  color: var(--fg);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-target-scans__age {
  font-size: 12px;
  text-align: right;
  color: var(--fg-faint);
}

@media (max-width: 639.98px) {
  .p-target-scans {
    overflow-x: auto;
  }

  .p-target-scans__head,
  .p-target-scans__row {
    min-width: 520px;
  }
}
</style>
