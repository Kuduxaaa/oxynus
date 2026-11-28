<script setup lang="ts">
/**
 * Legend line: done, in progress and planned counts with their swatches.
 */

import type { StatusCounts } from '../../../roadmap/types'

defineProps<{
  counts: StatusCounts
}>()
</script>

<template>
  <dl class="kuro-counts">
    <div class="kuro-counts__item is-done">
      <dt>Done</dt>
      <dd>{{ counts.done }}</dd>
    </div>
    <div class="kuro-counts__item is-progress">
      <dt>In progress</dt>
      <dd>{{ counts.progress }}</dd>
    </div>
    <div class="kuro-counts__item is-planned">
      <dt>Planned</dt>
      <dd>{{ counts.planned }}</dd>
    </div>
  </dl>
</template>
