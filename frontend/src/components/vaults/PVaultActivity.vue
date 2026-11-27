<script setup lang="ts">
/**
 * Latest scans and findings of the vault as a quiet timeline; each entry
 * opens its page.
 */

import { shortAge, useVaultActivity, type ActivityKind } from '@/composables/useVaultActivity'

const COLORS: Record<ActivityKind, string> = {
  'scan':        'var(--sev-info)',
  'scan-failed': 'var(--err)',
  'finding':     'var(--sev-high)',
}

const { events } = useVaultActivity()
</script>

<template>
  <section class="p-vault-activity">
    <h2>Recent activity</h2>

    <p v-if="!events.length" class="p-vault-activity__empty">No scans or findings yet. Add a target and run a scan to start.</p>

    <ol v-else>
      <li v-for="event in events" :key="event.key">
        <button type="button" :title="event.at.toLocaleString()" @click="event.open">
          <span class="p-vault-activity__rail"><span :style="{ background: COLORS[event.kind] }" /></span>
          <span class="p-vault-activity__text">{{ event.text }}</span>
          <span class="p-vault-activity__age">{{ shortAge(event.at) }}</span>
        </button>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.p-vault-activity h2 {
  margin: 0 0 12px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-vault-activity__empty {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-faint);
}

.p-vault-activity ol {
  margin: 0 -8px;
  padding: 0;
  list-style: none;
}

.p-vault-activity button {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 34px;
  padding: 0 8px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-vault-activity button:hover {
  background: var(--hover);
}

.p-vault-activity__rail {
  position: relative;
  display: flex;
  justify-content: center;
  align-self: stretch;
}

.p-vault-activity__rail::before {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: var(--line);
}

.p-vault-activity li:first-child .p-vault-activity__rail::before {
  top: 50%;
}

.p-vault-activity li:last-child .p-vault-activity__rail::before {
  bottom: 50%;
}

.p-vault-activity__rail span {
  position: relative;
  align-self: center;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  box-shadow: 0 0 0 3px var(--surface);
}

.p-vault-activity__text {
  font-size: 12.5px;
  color: var(--fg-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-vault-activity__age {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-faint);
}
</style>
