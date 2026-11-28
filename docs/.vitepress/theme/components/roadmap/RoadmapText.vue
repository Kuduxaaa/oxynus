<script setup lang="ts">
/**
 * Task or log text as plain runs and inline code, rendered without HTML
 * injection.
 */

import type { TextRun } from '../../../roadmap/types'

defineProps<{
  runs: TextRun[]
}>()
</script>

<template>
  <span class="kuro-runs"><template v-for="(run, index) in runs" :key="index"><code v-if="run.code">{{ run.text }}</code><template v-else>{{ run.text }}</template></template></span>
</template>
