<script setup lang="ts">
/**
 * Quiet hours at the foot of the notifications popover: pause for a
 * while, or keep a daily maintenance window in this browser's time
 * zone. Notifications raised meanwhile are held and appear when it ends.
 */

import { computed, onMounted, ref } from 'vue'
import { notificationsApi } from '@/api/resources'
import type { QuietHours } from '@/api/types'
import { useUiStore } from '@/stores/ui'

const ui = useUiStore()

const quiet = ref<QuietHours>({ until: null, daily: null })
const start = ref<string>('22:00')
const end = ref<string>('07:00')

const PAUSES = [{ hours: 1, label: '1 h' }, { hours: 8, label: '8 h' }, { hours: 24, label: '24 h' }]

onMounted(async () => {
  quiet.value = await notificationsApi.quiet().catch(() => quiet.value)
  start.value = quiet.value.daily?.start ?? start.value
  end.value = quiet.value.daily?.end ?? end.value
})

const pausedUntil = computed<Date | null>(() => {
  const until = quiet.value.until ? new Date(quiet.value.until) : null

  return until && until.getTime() > Date.now() ? until : null
})

async function save(next: QuietHours): Promise<void> {
  try {
    quiet.value = await notificationsApi.setQuiet(next)
  } catch (failure) {
    ui.fail(failure)
  }
}

function pause(hours: number | null): void {
  void save({ ...quiet.value, until: hours === null ? null : new Date(Date.now() + hours * 3_600_000).toISOString() })
}

function setDaily(on: boolean): void {
  void save({ ...quiet.value, daily: on ? { start: start.value, end: end.value, tz: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC' } : null })
}
</script>

<template>
  <footer class="p-quiet">
    <div class="p-quiet__row">
      <span>{{ pausedUntil ? `Paused until ${pausedUntil.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : 'Pause' }}</span>
      <span class="p-quiet__actions">
        <button v-if="pausedUntil" type="button" @click="pause(null)">Resume</button>
        <button v-for="item in PAUSES" v-else :key="item.hours" type="button" @click="pause(item.hours)">{{ item.label }}</button>
      </span>
    </div>
    <div class="p-quiet__row">
      <label class="p-quiet__check">
        <input type="checkbox" :checked="quiet.daily !== null" @change="setDaily(($event.target as HTMLInputElement).checked)" />
        Quiet daily
      </label>
      <span class="p-quiet__actions">
        <input v-model="start" type="time" aria-label="Quiet from" @change="quiet.daily && setDaily(true)" />
        <span aria-hidden="true">–</span>
        <input v-model="end" type="time" aria-label="Quiet until" @change="quiet.daily && setDaily(true)" />
      </span>
    </div>
  </footer>
</template>

<style scoped>
.p-quiet {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--fg-muted);
}

.p-quiet__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.p-quiet__actions {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.p-quiet button {
  padding: 2px 7px;
  border: 0;
  border-radius: var(--r-1);
  background: none;
  color: var(--fg-muted);
  font: inherit;
  cursor: pointer;
}

.p-quiet button:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-quiet__check {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.p-quiet input[type='time'] {
  padding: 1px 4px;
  border: 1px solid var(--line);
  border-radius: var(--r-1);
  background: var(--field, transparent);
  color: var(--fg);
  font: 11.5px var(--font-mono);
}
</style>
