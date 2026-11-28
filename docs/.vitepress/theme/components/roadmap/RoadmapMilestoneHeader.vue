<script setup lang="ts">
/**
 * Summary above a milestone page (roadmap/m0…m9): priority, progress bar,
 * counts and a link back to the overview. Renders nothing elsewhere.
 */

import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

import { data } from '../../data/roadmap.data'

import RoadmapBar from './RoadmapBar.vue'
import RoadmapCounts from './RoadmapCounts.vue'

const { page } = useData()

const milestone = computed(() => data.milestones.find((entry) => entry.path === page.value.relativePath))

const donePercent = computed(() => {
  const counts = milestone.value?.counts

  return counts?.total ? Math.round((counts.done / counts.total) * 100) : 0
})
</script>

<template>
  <section v-if="milestone" class="kuro-mhead" aria-label="Milestone progress">
    <div class="kuro-mhead__top">
      <a class="kuro-mhead__back" :href="withBase('/roadmap/')">Roadmap</a>
      <span class="kuro-mhead__sep" aria-hidden="true">/</span>
      <span class="kuro-mhead__id">{{ milestone.id }}</span>
      <span v-if="milestone.priority" class="kuro-mcard__priority">{{ milestone.priority }}</span>
    </div>

    <div class="kuro-mhead__progress">
      <span class="kuro-mhead__percent">{{ donePercent }}<small>%</small></span>
      <div class="kuro-mhead__bar">
        <RoadmapBar :counts="milestone.counts" />
        <RoadmapCounts :counts="milestone.counts" />
      </div>
    </div>
  </section>
</template>
