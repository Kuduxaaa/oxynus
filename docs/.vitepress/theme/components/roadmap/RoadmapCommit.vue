<script setup lang="ts">
/**
 * A commit hash as a small mono chip linking to the commit on GitHub.
 */

import { data } from '../../data/roadmap.data'

defineProps<{
  hash: string
}>()
</script>

<template>
  <a
    class="kuro-commit"
    :href="`${data.repository}/commit/${hash}`"
    target="_blank"
    rel="noreferrer"
    :title="`Commit ${hash} on GitHub`"
  ><code>{{ hash }}</code></a>
</template>
