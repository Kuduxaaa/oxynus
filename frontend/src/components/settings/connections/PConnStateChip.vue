<script setup lang="ts">
/**
 * Status chip of a token or agent: a dot and the backend's status word.
 * Only a status from real activity reads as connected.
 */

import { computed } from 'vue'

interface Props {
  status: string
}

const props = defineProps<Props>()

const TONES: Record<string, string> = {
  active:       'var(--ok)',
  connected:    'var(--ok)',
  connecting:   'var(--warn)',
  degraded:     'var(--warn)',
  expired:      'var(--fg-faint)',
  disconnected: 'var(--fg-faint)',
  revoked:      'var(--err)',
}

const tone = computed<string>(() => TONES[props.status] ?? 'var(--fg-faint)')
</script>

<template>
  <span class="p-conn-chip" :class="`is-${status}`">
    <span class="p-conn-chip__dot" :style="{ background: tone }" aria-hidden="true" />
    {{ status }}
  </span>
</template>

<style scoped>
.p-conn-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 22px;
  padding: 0 9px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 11px;
  font-weight: 500;
  color: var(--fg-subtle);
  white-space: nowrap;
}

.p-conn-chip.is-connected,
.p-conn-chip.is-active {
  color: var(--fg);
}

.p-conn-chip__dot {
  width: 6px;
  height: 6px;
  border-radius: var(--r-full);
}

.p-conn-chip.is-connected .p-conn-chip__dot {
  box-shadow: 0 0 0 3px var(--sev-low-bg);
}
</style>
