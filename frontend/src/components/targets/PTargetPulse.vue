<script setup lang="ts">
/**
 * The target at a glance: one quiet row of figures (status, findings with
 * their severity mix, scans, last scanned, risk). Findings and scans open
 * their tab.
 */

import { computed } from 'vue'
import type { Target } from '@/types'
import type { SeverityKey } from '@/composables/useTargetDetail'
import { fmtRel } from '@/utils/time'

interface Props {
  target: Target
  scans:  number
  mix:    { sev: SeverityKey; count: number; share: number }[]
}

const props = defineProps<Props>()

const emit = defineEmits<{ tab: [id: 'findings' | 'scans'] }>()

const STATUS_TONES: Record<string, string> = {
  ACTIVE:      'var(--ok)',
  VULNERABLE:  'var(--sev-high)',
  ARCHIVED:    'var(--fg-faint)',
  BLACKLISTED: 'var(--err)',
}

const tone = computed<string>(() => STATUS_TONES[props.target.status] ?? 'var(--fg-faint)')
</script>

<template>
  <section class="p-target-pulse" aria-label="Target overview">
    <div class="p-target-pulse__figure is-static">
      <span class="p-target-pulse__label">Status</span>
      <span class="p-target-pulse__value is-text">
        <span class="p-target-pulse__status" :style="{ background: tone }" />
        {{ target.status.toLowerCase() }}
      </span>
    </div>

    <button type="button" class="p-target-pulse__figure" @click="emit('tab', 'findings')">
      <span class="p-target-pulse__label">Findings</span>
      <span class="p-target-pulse__value">{{ target.findings_count.toLocaleString() }}</span>
      <span v-if="mix.length" class="p-target-pulse__mix" aria-hidden="true">
        <span v-for="part in mix" :key="part.sev" :style="{ width: `${part.share}%`, background: `var(--sev-${part.sev})` }" />
      </span>
      <span v-else class="p-target-pulse__sub">None yet</span>
    </button>

    <button type="button" class="p-target-pulse__figure" @click="emit('tab', 'scans')">
      <span class="p-target-pulse__label">Scans</span>
      <span class="p-target-pulse__value">{{ scans.toLocaleString() }}</span>
      <span class="p-target-pulse__sub">{{ target.last_scanned_at ? `last ${fmtRel(target.last_scanned_at)}` : 'Never scanned' }}</span>
    </button>

    <div class="p-target-pulse__figure is-static">
      <span class="p-target-pulse__label">Risk</span>
      <span class="p-target-pulse__value">{{ target.risk_score }}</span>
      <span class="p-target-pulse__sub">out of 100</span>
    </div>

    <div class="p-target-pulse__figure is-static">
      <span class="p-target-pulse__label">Added</span>
      <span class="p-target-pulse__value is-text">{{ target.created_at ? fmtRel(target.created_at) : 'Unknown' }}</span>
    </div>
  </section>
</template>

<style scoped>
.p-target-pulse {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 4px;
}

.p-target-pulse__figure {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  min-width: 0;
  padding: 14px 16px;
  border-radius: var(--r-3);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-target-pulse__figure:not(.is-static):hover {
  background: var(--hover);
}

.p-target-pulse__label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-target-pulse__value {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
  color: var(--fg);
}

.p-target-pulse__value.is-text {
  font-size: 18px;
  line-height: 1.6;
}

.p-target-pulse__status {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.p-target-pulse__sub {
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-target-pulse__mix {
  display: flex;
  gap: 2px;
  width: 100%;
  max-width: 160px;
  height: 5px;
  margin-top: 6px;
  border-radius: 999px;
  overflow: hidden;
}

.p-target-pulse__mix span {
  min-width: 4px;
  height: 100%;
}

@media (max-width: 1100px) {
  .p-target-pulse {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 639.98px) {
  .p-target-pulse {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 2px;
    padding: 4px;
    border-radius: var(--r-4);
    background: var(--surface-2);
    box-shadow: inset 0 0 0 1px var(--line);
  }

  .p-target-pulse__figure {
    padding: 10px;
  }

  .p-target-pulse__label {
    font-size: 10px;
  }

  .p-target-pulse__value {
    font-size: 21px;
  }

  .p-target-pulse__value.is-text {
    font-size: 14px;
  }

  .p-target-pulse__sub {
    font-size: 11px;
  }
}
</style>
