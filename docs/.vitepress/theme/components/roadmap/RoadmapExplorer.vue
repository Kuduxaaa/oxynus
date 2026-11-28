<script setup lang="ts">
/**
 * Every roadmap task, filtered by status (All / Done / In progress /
 * Planned) and grouped by milestone and section.
 */

import { computed, ref } from 'vue'
import { withBase } from 'vitepress'

import type { RoadmapMilestone, TaskStatus } from '../../../roadmap/types'

import { data } from '../../data/roadmap.data'
import { useKuro } from '../../i18n'

import RoadmapTaskRow from './RoadmapTaskRow.vue'

type Filter = 'all' | TaskStatus

const { strings } = useKuro()

const filters = computed<{ value: Filter, label: string, count: number }[]>(() => {
  const labels = strings.value.roadmap

  return [
    { value: 'all',      label: labels.all,             count: data.counts.total },
    { value: 'done',     label: labels.states.done,     count: data.counts.done },
    { value: 'progress', label: labels.states.progress, count: data.counts.progress },
    { value: 'planned',  label: labels.states.planned,  count: data.counts.planned },
  ]
})

const active = ref<Filter>('progress')

/**
 * A milestone reduced to the sections and tasks the filter keeps.
 *
 * @param milestone Milestone from the roadmap data.
 */
function filtered(milestone: RoadmapMilestone): RoadmapMilestone {
  const keep = (status: TaskStatus): boolean => active.value === 'all' || status === active.value

  return {
    ...milestone,
    sections: milestone.sections
      .map((section) => ({ ...section, tasks: section.tasks.filter((task) => keep(task.status)) }))
      .filter((section) => section.tasks.length > 0),
  }
}

const groups = computed(() =>
  data.milestones
    .map(filtered)
    .filter((milestone) => milestone.sections.length > 0),
)

/**
 * Tasks a filtered milestone still holds.
 *
 * @param milestone Filtered milestone.
 */
function taskCount(milestone: RoadmapMilestone): number {
  return milestone.sections.reduce((sum, section) => sum + section.tasks.length, 0)
}
</script>

<template>
  <section class="kuro-explorer" aria-labelledby="kuro-explorer-title">
    <header class="kuro-explorer__head">
      <h2 id="kuro-explorer-title" class="kuro-rm__h2">{{ strings.roadmap.every }}</h2>

      <div class="kuro-tabs" role="tablist" :aria-label="strings.roadmap.filterBy">
        <button
          v-for="filter in filters"
          :key="filter.value"
          type="button"
          role="tab"
          class="kuro-tabs__tab"
          :class="[`is-${filter.value}`, { 'is-active': active === filter.value }]"
          :aria-selected="active === filter.value"
          @click="active = filter.value"
        >
          <span class="kuro-tabs__dot" aria-hidden="true" />
          {{ filter.label }}
          <span class="kuro-tabs__count">{{ filter.count }}</span>
        </button>
      </div>
    </header>

    <div class="kuro-explorer__groups" role="tabpanel">
      <details
        v-for="milestone in groups"
        :key="`${active}-${milestone.id}`"
        class="kuro-group"
        :open="active !== 'all'"
      >
        <summary class="kuro-group__summary">
          <span class="kuro-group__id">{{ milestone.id }}</span>
          <span class="kuro-group__name">{{ milestone.name }}</span>
          <span class="kuro-group__count">{{ taskCount(milestone) }}</span>
        </summary>

        <div v-for="section in milestone.sections" :key="section.code + section.name" class="kuro-group__section">
          <h3 class="kuro-group__title">
            <span v-if="section.code" class="kuro-group__code">{{ section.code }}</span>
            {{ section.name }}
            <span v-if="section.priority" class="kuro-group__priority">{{ section.priority }}</span>
          </h3>

          <ul class="kuro-rows">
            <RoadmapTaskRow v-for="(task, index) in section.tasks" :key="index" :task="task" />
          </ul>
        </div>

        <a class="kuro-group__link" :href="withBase(milestone.link)">{{ strings.roadmap.open(milestone.id) }}</a>
      </details>
    </div>
  </section>
</template>
