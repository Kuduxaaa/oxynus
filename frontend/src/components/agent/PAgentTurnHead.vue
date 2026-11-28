<script setup lang="ts">
/**
 * The header of an agent turn: monogram and name once per turn, the
 * time faint and shown on hover or focus within the turn.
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
    <PAgentMonogram :name="name" :size="18" />
    <strong>{{ name }}</strong>
    <time v-if="time" class="p-tturn__time" :datetime="at ?? undefined">{{ time }}</time>
  </header>
</template>
