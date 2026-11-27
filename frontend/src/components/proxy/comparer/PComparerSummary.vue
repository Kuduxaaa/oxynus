<script setup lang="ts">
/**
 * Diff summary at the end of the Comparer controls.
 *
 * Shows "Identical" or the added, removed and changed line counts, and
 * the buttons that jump to the previous or next change.
 */

import PIcon from '@/components/atoms/PIcon.vue'

interface Props {
  identical: boolean
  added:     number
  removed:   number
  changed:   number
  changes:   number
}

defineProps<Props>()

const emit = defineEmits<{ jump: [step: number] }>()
</script>

<template>
  <span v-if="identical" class="p-compare__same"><PIcon name="check" :size="12" /> Identical</span>
  <span v-else class="p-compare__stats">
    <b class="is-add">+{{ added }}</b>
    <b class="is-del">−{{ removed }}</b>
    <b class="is-chg">~{{ changed }}</b>
  </span>

  <button type="button" class="p-compare__nav" aria-label="Previous change" :disabled="!changes" @click="emit('jump', -1)">↑</button>
  <button type="button" class="p-compare__nav" aria-label="Next change" :disabled="!changes" @click="emit('jump', 1)">↓</button>
</template>

<style scoped>
.p-compare__stats {
  display: flex;
  gap: 10px;
  font-family: var(--font-mono);
  font-size: 12px;
}

.is-add {
  color: var(--ok);
}

.is-del {
  color: var(--err);
}

.is-chg {
  color: var(--warn);
}

.p-compare__same {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--ok);
}

.p-compare__nav {
  width: 26px;
  height: 26px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-compare__nav:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}
</style>
