<script setup lang="ts">
/**
 * The vault's attacks in the proxy sidebar, like Repeater tabs: a status
 * dot (pulsing while running), the name, and progress. Picking one opens
 * it in Intruder.
 */

import { useIntruderStore } from '@/stores/intruder'

const emit = defineEmits<{ pick: [id: number] }>()

const intruder = useIntruderStore()

function progress(sent: number, total: number): string {
  return total ? `${Math.round((sent / total) * 100)}%` : ''
}
</script>

<template>
  <div class="p-intruder-list">
    <button
      v-for="attack in intruder.attacks.slice(0, 12)"
      :key="attack.id"
      type="button"
      class="p-intruder-item"
      :class="{ 'is-active': intruder.activeId === attack.id }"
      :title="`${attack.name} · ${attack.status}`"
      @click="emit('pick', attack.id)"
    >
      <span class="p-intruder-item__dot" :class="`is-${attack.status}`" />
      <span class="p-intruder-item__name">{{ attack.name }}</span>
      <span class="p-intruder-item__meta">{{ attack.status === 'draft' ? 'draft' : progress(attack.sent, attack.total) }}</span>
    </button>
  </div>
</template>

<style scoped>
.p-intruder-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-intruder-item {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  color: var(--fg-muted);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease), color var(--dur-fast) var(--ease);
}

.p-intruder-item:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-intruder-item.is-active {
  color: var(--fg);
  background: var(--surface-2);
}

.p-intruder-item__dot {
  width: 7px;
  height: 7px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-intruder-item__dot.is-running {
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
  animation: p-intruder-pulse 1.4s var(--ease) infinite;
}

.p-intruder-item__dot.is-completed {
  background: var(--ok);
}

.p-intruder-item__dot.is-paused {
  background: var(--sev-medium);
}

.p-intruder-item__dot.is-failed,
.p-intruder-item__dot.is-cancelled {
  background: var(--err);
}

.p-intruder-item__name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-intruder-item__meta {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}

@keyframes p-intruder-pulse {
  50% {
    box-shadow: 0 0 0 5px transparent;
  }
}
</style>
