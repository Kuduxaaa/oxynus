<script setup lang="ts">
/**
 * What starts the workflow: you (always possible), a schedule (every 15
 * minutes to a week) or an event in the vault. A schedule or an event
 * starts a run once per slot or per event; steps that need you present
 * are refused in such runs, and the definition check says so.
 */

import type { WorkflowTrigger } from '@/api/workflowTypes'

const props = defineProps<{ triggers: WorkflowTrigger[]; events: string[] }>()

const emit = defineEmits<{ 'update:triggers': [triggers: WorkflowTrigger[]] }>()

const EVERY = [15, 60, 360, 720, 1440, 10080]

function label(minutes: number): string {
  return minutes < 60 ? `${minutes} minutes` : minutes < 1440 ? `${minutes / 60} hour${minutes === 60 ? '' : 's'}` : minutes === 1440 ? 'day' : 'week'
}

function replace(index: number, trigger: WorkflowTrigger | null): void {
  const next = [...props.triggers]

  if (trigger) {
    next.splice(index, 1, trigger)
  } else {
    next.splice(index, 1)
  }

  emit('update:triggers', next.length ? next : [{ kind: 'manual' }])
}

function add(kind: WorkflowTrigger['kind']): void {
  const trigger: WorkflowTrigger = kind === 'schedule' ? { kind, every_minutes: 1440 } : kind === 'event' ? { kind, event: props.events[0] ?? 'scan.completed' } : { kind }

  emit('update:triggers', [...props.triggers.filter((item) => item.kind !== 'manual' || kind === 'manual'), trigger])
}
</script>

<template>
  <div class="p-wftr" role="group" aria-label="Triggers">
    <span class="p-wftr__label">Starts</span>

    <span v-for="(trigger, index) in triggers" :key="index" class="p-wftr__chip">
      <template v-if="trigger.kind === 'manual'">when you run it</template>
      <template v-else-if="trigger.kind === 'schedule'">
        every
        <select :value="trigger.every_minutes" aria-label="Interval" @change="replace(index, { kind: 'schedule', every_minutes: Number(($event.target as HTMLSelectElement).value) })">
          <option v-for="minutes in EVERY" :key="minutes" :value="minutes">{{ label(minutes) }}</option>
        </select>
      </template>
      <template v-else>
        on
        <select :value="trigger.event" aria-label="Event" @change="replace(index, { kind: 'event', event: ($event.target as HTMLSelectElement).value })">
          <option v-for="name in events" :key="name" :value="name">{{ name }}</option>
        </select>
      </template>
      <button v-if="trigger.kind !== 'manual' || triggers.length > 1" type="button" :aria-label="'Remove trigger'" @click="replace(index, null)">×</button>
    </span>

    <select class="p-wftr__add" aria-label="Add a trigger" :value="''" @change="add(($event.target as HTMLSelectElement).value as WorkflowTrigger['kind']); ($event.target as HTMLSelectElement).value = ''">
      <option value="" disabled>+ trigger</option>
      <option value="schedule">On a schedule</option>
      <option value="event">On an event</option>
    </select>
  </div>
</template>

<style scoped>
.p-wftr {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-wftr__label {
  color: var(--fg-faint);
}

.p-wftr__chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  padding: 0 4px 0 10px;
  border-radius: 999px;
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg);
}

.p-wftr__chip select,
.p-wftr__add {
  border: 0;
  background: transparent;
  font: inherit;
  color: inherit;
}

.p-wftr__chip button {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: var(--fg-faint);
}

.p-wftr__chip button:hover {
  background: var(--surface-1);
  color: var(--fg);
}

.p-wftr__add {
  height: 26px;
  padding: 0 8px;
  border-radius: 999px;
  color: var(--fg-faint);
}
</style>
