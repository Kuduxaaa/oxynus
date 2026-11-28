<script setup lang="ts">
/**
 * The quiet label over an agent turn: the agent's name small and faint
 * (a conversation has one agent, so no monogram competes with the
 * reply), the time shown on hover or focus within the turn.
 */

import { computed } from 'vue'

interface Props {
  name: string
  at:   string | null
}

const props = defineProps<Props>()

const time = computed<string>(() => {
  const at = props.at ? new Date(props.at) : null

  return at && !Number.isNaN(at.getTime()) ? at.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''
})
</script>

<template>
  <header class="p-tturn__head">
    <span class="p-tturn__name">{{ name }}</span>
    <time v-if="time" class="p-tturn__time" :datetime="at ?? undefined">{{ time }}</time>
  </header>
</template>
