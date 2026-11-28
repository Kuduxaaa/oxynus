<script setup lang="ts">
/**
 * A commit hash as a small mono chip linking to the commit on GitHub.
 */

import { data } from '../../data/roadmap.data'
import { useKuro } from '../../i18n'

defineProps<{
  hash: string
}>()

const { strings } = useKuro()
</script>

<template>
  <a
    class="kuro-commit"
    :href="`${data.repository}/commit/${hash}`"
    target="_blank"
    rel="noreferrer"
    :title="strings.roadmap.commit(hash)"
  ><code>{{ hash }}</code></a>
</template>
