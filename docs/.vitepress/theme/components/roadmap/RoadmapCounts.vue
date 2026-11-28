<script setup lang="ts">
/**
 * Legend line: done, in progress and planned counts with their swatches.
 */

import type { StatusCounts } from '../../../roadmap/types'

import { useKuro } from '../../i18n'

defineProps<{
  counts: StatusCounts
}>()

const { strings } = useKuro()
</script>

<template>
  <dl class="kuro-counts">
    <div class="kuro-counts__item is-done">
      <dt>{{ strings.roadmap.states.done }}</dt>
      <dd>{{ counts.done }}</dd>
    </div>
    <div class="kuro-counts__item is-progress">
      <dt>{{ strings.roadmap.states.progress }}</dt>
      <dd>{{ counts.progress }}</dd>
    </div>
    <div class="kuro-counts__item is-planned">
      <dt>{{ strings.roadmap.states.planned }}</dt>
      <dd>{{ counts.planned }}</dd>
    </div>
  </dl>
</template>
