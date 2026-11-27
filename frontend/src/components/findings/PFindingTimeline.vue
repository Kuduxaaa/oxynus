<script setup lang="ts">
/**
 * What happened to a finding, from the timestamps the backend records.
 */

import { computed } from 'vue'
import type { Finding } from '@/types'
import { findingTimeline } from '@/utils/findingView'
import { fmtRel } from '@/utils/time'

interface Props {
  finding: Finding
}

const props = defineProps<Props>()

const events = computed(() => findingTimeline(props.finding))
</script>

<template>
  <ol class="p-finding-timeline">
    <li v-for="(event, index) in events" :key="index">
      <span class="p-finding-timeline__rail"><span /></span>
      <div>
        <strong>{{ event.text }}</strong>
        <span>{{ event.who }} · {{ fmtRel(event.at) }} · {{ event.at.toLocaleString() }}</span>
      </div>
    </li>
  </ol>
</template>

<style scoped>
.p-finding-timeline {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-finding-timeline li {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr);
  gap: 12px;
}

.p-finding-timeline__rail {
  position: relative;
  display: flex;
  justify-content: center;
}

.p-finding-timeline__rail::before {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: var(--line);
}

.p-finding-timeline li:first-child .p-finding-timeline__rail::before {
  top: 9px;
}

.p-finding-timeline li:last-child .p-finding-timeline__rail::before {
  bottom: calc(100% - 9px);
}

.p-finding-timeline__rail span {
  position: relative;
  width: 7px;
  height: 7px;
  margin-top: 6px;
  border-radius: 50%;
  background: var(--fg-subtle);
  box-shadow: 0 0 0 3px var(--surface);
}

.p-finding-timeline li:first-child .p-finding-timeline__rail span {
  background: var(--accent);
}

.p-finding-timeline li div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-bottom: 18px;
}

.p-finding-timeline strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--fg);
}

.p-finding-timeline li div span {
  font-size: 12px;
  color: var(--fg-faint);
}
</style>
