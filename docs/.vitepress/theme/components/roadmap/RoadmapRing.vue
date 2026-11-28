<script setup lang="ts">
/**
 * Progress ring for the whole roadmap: the done share as a calm arc, the
 * in-progress share as a vermillion arc after it, the percentage done in
 * the centre.
 */

import { computed } from 'vue'

import type { StatusCounts } from '../../../roadmap/types'

import { useKuro } from '../../i18n'
import { useReveal } from './useReveal'

const props = defineProps<{
  counts: StatusCounts
}>()

const radius        = 52
const circumference = 2 * Math.PI * radius

const revealed    = useReveal()
const { strings } = useKuro()

const doneShare     = computed(() => (props.counts.total ? props.counts.done / props.counts.total : 0))
const progressShare = computed(() => (props.counts.total ? props.counts.progress / props.counts.total : 0))
const donePercent   = computed(() => Math.round(doneShare.value * 100))

/**
 * Stroke dash for an arc covering a share of the circle.
 *
 * @param share Fraction between 0 and 1.
 */
function dash(share: number): string {
  const length = revealed.value ? share * circumference : 0

  return `${length} ${circumference}`
}
</script>

<template>
  <figure class="kuro-ring" :aria-label="strings.roadmap.ringLabel(donePercent)">
    <svg viewBox="0 0 128 128" aria-hidden="true">
      <circle class="kuro-ring__track" cx="64" cy="64" :r="radius" />
      <circle
        class="kuro-ring__arc is-progress"
        cx="64"
        cy="64"
        :r="radius"
        :stroke-dasharray="dash(progressShare)"
        :stroke-dashoffset="revealed ? -doneShare * circumference : 0"
      />
      <circle
        class="kuro-ring__arc is-done"
        cx="64"
        cy="64"
        :r="radius"
        :stroke-dasharray="dash(doneShare)"
      />
    </svg>

    <figcaption class="kuro-ring__label">
      <span class="kuro-ring__value">{{ donePercent }}<small>%</small></span>
      <span class="kuro-ring__caption">{{ strings.roadmap.ringDone }}</span>
    </figcaption>
  </figure>
</template>
