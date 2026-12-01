<script setup lang="ts">
/**
 * Your reports on the platforms, as last synced (account menu, Sync my
 * reports): title, the platform's own state as given, program, severity,
 * when reported, and the local findings linked to each. Phantom never
 * submits or changes a report; open it on the platform to act on it.
 * Every row has the same actions on right click, including its activity,
 * read now from the platform and not stored.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { bountyApi } from '@/api/resources'
import type { ExternalReport, ReportActivity } from '@/api/bountyTypes'
import { useUiStore } from '@/stores/ui'
import { reportMenu, type ExternalReportAction } from '@/utils/menus/program'
import { onMenuKey } from '@/utils/menuKey'
import { fmtRel } from '@/utils/time'

const props = defineProps<{ version: number }>()

const ui = useUiStore()

const rows = ref<ExternalReport[]>([])
const state = ref<string>('')
const activity = ref<Record<number, ReportActivity | 'loading'>>({})

const states = computed<string[]>(() => [...new Set(rows.value.map((row) => row.state))].sort())
const shown = computed<ExternalReport[]>(() => (state.value ? rows.value.filter((row) => row.state === state.value) : rows.value))

async function load(): Promise<void> {
  rows.value = await bountyApi.reports().catch(() => [])
}

onMounted(load)
watch(() => props.version, () => void load())

async function run(action: ExternalReportAction, row: ExternalReport): Promise<void> {
  if (action === 'open') {
    window.open(row.url, '_blank', 'noopener,noreferrer')
  } else if (action === 'activity') {
    activity.value = { ...activity.value, [row.id]: 'loading' }

    try {
      activity.value = { ...activity.value, [row.id]: await bountyApi.activity(row.id) }
    } catch (failure) {
      const { [row.id]: _gone, ...rest } = activity.value

      activity.value = rest
      ui.fail(failure)
    }
  } else {
    try {
      await navigator.clipboard.writeText(row.url)
      ui.notify('Report link copied')
    } catch (failure) {
      ui.fail(failure)
    }
  }
}
</script>

<template>
  <PEmptyTorii v-if="!rows.length" title="No reports synced" hint="Right click an account and choose Sync my reports. Reports are read only; Phantom never submits." />

  <div v-else class="p-reports">
    <div class="p-reports__filters" role="group" aria-label="Report state">
      <button type="button" :aria-pressed="state === ''" @click="state = ''">All <span>{{ rows.length }}</span></button>
      <button v-for="value in states" :key="value" type="button" :aria-pressed="state === value" @click="state = value">
        {{ value.replace(/[-_]/g, ' ') }} <span>{{ rows.filter((row) => row.state === value).length }}</span>
      </button>
    </div>

    <ul class="p-reports__list" aria-label="Reports">
      <li v-for="row in shown" :key="row.id">
        <ContextMenu :modal="false">
          <ContextMenuTrigger as-child>
            <button type="button" class="p-reports__row" @click="run('open', row)" @keydown="onMenuKey">
              <span class="p-reports__main">
                <strong>{{ row.title }}</strong>
                <small>#{{ row.provider_id }}<template v-if="row.program_handle"> · {{ row.program_handle }}</template><template v-if="row.reported_at"> · {{ fmtRel(new Date(row.reported_at)) }}</template></small>
              </span>
              <span class="p-reports__state">{{ row.state.replace(/[-_]/g, ' ') }}</span>
              <span class="p-reports__meta">{{ row.severity ?? 'no rating' }}</span>
              <span class="p-reports__meta">{{ row.finding_ids.length ? `${row.finding_ids.length} linked` : 'not linked' }}</span>
            </button>
          </ContextMenuTrigger>
          <PObjectMenu :items="reportMenu()" :label="row.title" @pick="(action: ExternalReportAction) => run(action, row)" />
        </ContextMenu>
        <p v-if="activity[row.id] === 'loading'" class="p-reports__activity" role="status">Reading the activity…</p>
        <ol v-else-if="activity[row.id]" class="p-reports__activity" aria-label="Activity, read now from the platform">
          <li v-if="!(activity[row.id] as ReportActivity).activities.length">No activity listed by the platform.</li>
          <li v-for="(item, index) in (activity[row.id] as ReportActivity).activities" :key="index">
            <time>{{ item.at ? new Date(item.at).toLocaleString() : '' }}</time> {{ item.kind.replace(/^activity-/, '').replace(/[-_]/g, ' ') }}<template v-if="item.detail"> · {{ item.detail }}</template>
          </li>
        </ol>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.p-reports__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.p-reports__filters button {
  padding: 3px 10px;
  border: 0;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  font: inherit;
  font-size: 12px;
  text-transform: capitalize;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-reports__filters button[aria-pressed='true'] {
  background: var(--accent-soft);
  color: var(--accent);
}

.p-reports__filters span {
  margin-left: 4px;
  color: var(--fg-faint);
}

.p-reports__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-reports__row {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 12px 10px;
  border: 0;
  border-bottom: 1px solid var(--line);
  background: transparent;
  font: inherit;
  text-align: left;
  color: var(--fg);
  cursor: pointer;
}

.p-reports__row:hover,
.p-reports__row:focus-visible,
.p-reports__row[data-state='open'] {
  background: var(--hover);
}

.p-reports__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-reports__main strong {
  font-size: 13.5px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-reports__main small,
.p-reports__meta {
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-reports__meta {
  flex-shrink: 0;
  width: 90px;
}

.p-reports__state {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  font-size: 11px;
  font-weight: 500;
  text-transform: capitalize;
}

.p-reports__activity {
  margin: 4px 0 10px 14px;
  padding: 8px 12px;
  border-left: 2px solid var(--line);
  font-size: 12px;
  color: var(--fg-muted);
  list-style: none;
}

.p-reports__activity li + li {
  margin-top: 4px;
}

.p-reports__activity time {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}
</style>
