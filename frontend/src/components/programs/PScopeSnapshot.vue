<script setup lang="ts">
/**
 * One scope snapshot: what changed since the one before (added,
 * removed, changed items, and whether it widened what may be tested),
 * then every item with whether it is in scope and eligible for a bounty,
 * kept apart, and the platform's instructions.
 */

import type { ScopeSnapshot } from '@/api/bountyTypes'
import { changeLine, itemLine } from '@/utils/bounty'

defineProps<{ snapshot: ScopeSnapshot }>()
</script>

<template>
  <div class="p-snapshot">
    <div v-if="snapshot.diff" class="p-snapshot__diff" :class="{ 'is-widened': snapshot.widened }">
      <strong>{{ snapshot.widened ? 'Scope widened' : 'Scope changed' }}</strong>
      <ul>
        <li v-for="item in snapshot.diff.added" :key="`a${item.provider_id}`" class="is-added">+ {{ item.identifier }} <small>{{ itemLine(item) }}</small></li>
        <li v-for="item in snapshot.diff.removed" :key="`r${item.provider_id}`" class="is-removed">− {{ item.identifier }}</li>
        <li v-for="change in snapshot.diff.changed" :key="`c${change.provider_id}`">~ {{ change.identifier }} <small>{{ changeLine(change) }}</small></li>
      </ul>
    </div>

    <ul class="p-snapshot__items" aria-label="Scope items">
      <li v-for="item in snapshot.items" :key="item.provider_id" :class="{ 'is-out': !item.in_scope }">
        <span class="p-snapshot__type">{{ item.asset_type }}</span>
        <span class="p-snapshot__main">
          <code>{{ item.identifier }}</code>
          <small>{{ itemLine(item) }}</small>
          <span v-if="item.instruction" class="p-snapshot__note">{{ item.instruction }}</span>
        </span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.p-snapshot {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.p-snapshot__diff {
  padding: 10px 12px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  font-size: 12.5px;
}

.p-snapshot__diff.is-widened {
  box-shadow: inset 2px 0 0 var(--accent);
}

.p-snapshot__diff ul,
.p-snapshot__items {
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
}

.p-snapshot__diff li {
  padding: 2px 0;
  font-family: var(--font-mono);
  font-size: 12px;
}

.p-snapshot__diff small,
.p-snapshot__main small {
  font-family: var(--font-sans, inherit);
  color: var(--fg-muted);
}

.p-snapshot__diff .is-removed {
  color: var(--err);
}

.p-snapshot__items li {
  display: flex;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--line);
}

.p-snapshot__items li.is-out code {
  text-decoration: line-through;
  color: var(--fg-muted);
}

.p-snapshot__type {
  flex-shrink: 0;
  width: 96px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--fg-faint);
}

.p-snapshot__main {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.p-snapshot__main code {
  font-family: var(--font-mono);
  font-size: 12.5px;
  word-break: break-all;
}

.p-snapshot__note {
  font-size: 12px;
  line-height: 1.5;
  color: var(--fg-muted);
}
</style>
