<script setup lang="ts">
/**
 * One roadmap task: status check, text, optional milestone tag and its
 * commit chips.
 */

import type { RoadmapTask } from '../../../roadmap/types'

import RoadmapCommit from './RoadmapCommit.vue'
import RoadmapText from './RoadmapText.vue'
import { useKuro } from '../../i18n'

defineProps<{
  task       : RoadmapTask
  milestone? : string
}>()

const { strings } = useKuro()
</script>

<template>
  <li class="kuro-row" :class="`is-${task.status}`">
    <span class="kuro-task__check" role="img" :aria-label="strings.roadmap.states[task.status]" />

    <div class="kuro-row__body">
      <span v-if="milestone" class="kuro-row__tag">{{ milestone }}</span>
      <RoadmapText class="kuro-row__text" :runs="task.text" />

      <span v-if="task.commits.length" class="kuro-row__commits">
        <RoadmapCommit v-for="hash in task.commits.slice(0, 3)" :key="hash" :hash="hash" />
        <span v-if="task.commits.length > 3" class="kuro-row__more">+{{ task.commits.length - 3 }}</span>
      </span>
    </div>
  </li>
</template>
