<script setup lang="ts">
/**
 * The label over an agent turn: a small monogram of the agent and its
 * name, one step quieter than the reply it introduces, so the change of
 * speaker reads at a glance without turning the reply into a bubble.
 * The time shows on hover or focus within the turn.
 */

import { computed } from 'vue'
import PAgentMonogram from './PAgentMonogram.vue'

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
    <PAgentMonogram :name="name" :size="20" class="p-tturn__mono" />
    <span class="p-tturn__name">{{ name }}</span>
    <time v-if="time" class="p-tturn__time" :datetime="at ?? undefined">{{ time }}</time>
  </header>
</template>
