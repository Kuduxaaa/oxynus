<script setup lang="ts">
/**
 * Milestone card on the roadmap overview: id, name, priority, segmented
 * bar and counts, linking to the milestone page.
 */

import { computed } from 'vue'
import { withBase } from 'vitepress'

import type { RoadmapMilestone } from '../../../roadmap/types'

import RoadmapBar from './RoadmapBar.vue'

const props = defineProps<{
  milestone: RoadmapMilestone
}>()

const donePercent = computed(() => {
  const { done, total } = props.milestone.counts

  return total ? Math.round((done / total) * 100) : 0
})
</script>

<template>
  <a class="kuro-mcard" :href="withBase(milestone.link)">
    <header class="kuro-mcard__head">
      <span class="kuro-mcard__id">{{ milestone.id }}</span>
      <span v-if="milestone.priority" class="kuro-mcard__priority">{{ milestone.priority }}</span>
    </header>

    <h3 class="kuro-mcard__name">{{ milestone.name }}</h3>

    <RoadmapBar :counts="milestone.counts" size="sm" />

    <footer class="kuro-mcard__foot">
      <span class="kuro-mcard__percent">{{ donePercent }}%</span>
      <span class="kuro-mcard__stats">
        <span class="is-done">{{ milestone.counts.done }}</span>
        <span class="is-progress">{{ milestone.counts.progress }}</span>
        <span class="is-planned">{{ milestone.counts.planned }}</span>
      </span>
    </footer>
  </a>
</template>
