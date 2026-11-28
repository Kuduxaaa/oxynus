<script setup lang="ts">
/**
 * Roadmap overview (layout `RoadmapOverview`, docs/roadmap/index.md):
 * overall progress, milestone cards, what is being built now, what shipped
 * most recently, and every task by status.
 */

import { computed, ref } from 'vue'
import { withBase } from 'vitepress'

import { data } from '../../data/roadmap.data'

import RoadmapBar from './RoadmapBar.vue'
import RoadmapCommit from './RoadmapCommit.vue'
import RoadmapCounts from './RoadmapCounts.vue'
import RoadmapExplorer from './RoadmapExplorer.vue'
import RoadmapMilestoneCard from './RoadmapMilestoneCard.vue'
import RoadmapRing from './RoadmapRing.vue'
import RoadmapTaskRow from './RoadmapTaskRow.vue'
import RoadmapText from './RoadmapText.vue'

const buildingLimit = 8

const showAllBuilding = ref<boolean>(false)

const building = computed(() =>
  data.milestones.flatMap((milestone) =>
    milestone.sections.flatMap((section) =>
      section.tasks
        .filter((task) => task.status === 'progress')
        .map((task) => ({ task, milestone: milestone.id })),
    ),
  ),
)

const shownBuilding = computed(() =>
  showAllBuilding.value ? building.value : building.value.slice(0, buildingLimit),
)
</script>

<template>
  <div class="kuro-rm">
    <header class="kuro-rm__hero">
      <div class="kuro-rm__intro">
        <p class="kuro-eyebrow">Roadmap</p>
        <h1 class="kuro-rm__title">Building Phantom in the open</h1>
        <p class="kuro-rm__lede">
          {{ data.counts.total }} tasks across {{ data.milestones.length }} milestones, read from the
          milestone files when this site is built. Done is a checked task, in progress is an open
          task with delivered work recorded against it, planned has nothing delivered yet.
        </p>

        <div class="kuro-rm__overall">
          <RoadmapBar :counts="data.counts" />
          <RoadmapCounts :counts="data.counts" />
        </div>

        <nav class="kuro-rm__links" aria-label="Roadmap references">
          <a :href="withBase('/roadmap/status')">Status and limitations</a>
          <a :href="withBase('/roadmap/verification-log')">Verification log</a>
          <a :href="withBase('/roadmap/parity-matrix')">Parity matrix</a>
          <a :href="withBase('/roadmap/definition-of-done')">Definition of done</a>
        </nav>
      </div>

      <RoadmapRing :counts="data.counts" />
    </header>

    <section aria-labelledby="kuro-rm-milestones">
      <h2 id="kuro-rm-milestones" class="kuro-rm__h2">Milestones</h2>

      <div class="kuro-mcards">
        <RoadmapMilestoneCard
          v-for="milestone in data.milestones"
          :key="milestone.id"
          :milestone="milestone"
        />
      </div>
    </section>

    <div class="kuro-rm__split">
      <section aria-labelledby="kuro-rm-building">
        <h2 id="kuro-rm-building" class="kuro-rm__h2">
          Now building
          <span class="kuro-rm__h2-count">{{ building.length }}</span>
        </h2>

        <ul class="kuro-rows kuro-panel">
          <RoadmapTaskRow
            v-for="(entry, index) in shownBuilding"
            :key="index"
            :task="entry.task"
            :milestone="entry.milestone"
          />
        </ul>

        <button
          v-if="building.length > buildingLimit"
          type="button"
          class="kuro-rm__more"
          @click="showAllBuilding = !showAllBuilding"
        >
          {{ showAllBuilding ? 'Show fewer' : `Show all ${building.length}` }}
        </button>
      </section>

      <section aria-labelledby="kuro-rm-shipped">
        <h2 id="kuro-rm-shipped" class="kuro-rm__h2">Recently shipped</h2>

        <ol class="kuro-shipped kuro-panel">
          <li v-for="entry in data.shipped" :key="entry.commit" class="kuro-shipped__item">
            <RoadmapCommit :hash="entry.commit" />
            <RoadmapText class="kuro-shipped__text" :runs="entry.delivered" />
          </li>
        </ol>

        <a class="kuro-rm__more" :href="withBase('/roadmap/verification-log')">Full verification log →</a>
      </section>
    </div>

    <RoadmapExplorer />
  </div>
</template>
