<script setup lang="ts">
/**
 * Segmented progress bar: done, in progress and planned shares of a
 * milestone or of the whole roadmap. Grows from empty on mount.
 */

import type { StatusCounts } from '../../../roadmap/types'

import { percent, useReveal } from './useReveal'

const props = withDefaults(defineProps<{
  counts : StatusCounts
  size?  : 'sm' | 'md'
}>(), {
  size: 'md',
})

const revealed = useReveal()

const label = (): string =>
  `${props.counts.done} done, ${props.counts.progress} in progress, ${props.counts.planned} planned of ${props.counts.total}`
</script>

<template>
  <div class="kuro-bar" :class="`is-${size}`" role="img" :aria-label="label()">
    <span
      class="kuro-bar__seg is-done"
      :style="{ width: revealed ? percent(counts.done, counts.total) : '0%' }"
    />
    <span
      class="kuro-bar__seg is-progress"
      :style="{ width: revealed ? percent(counts.progress, counts.total) : '0%' }"
    />
  </div>
</template>
