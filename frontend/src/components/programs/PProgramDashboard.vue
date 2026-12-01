<script setup lang="ts">
/**
 * The top of a program's panel: the scope version (snapshots kept) and
 * its latest change, and, with a vault, the engagement rules in force
 * (active testing or why it is off, the window, the daily budget) and the
 * research done there (targets, findings by status, report drafts, last
 * activity).
 */

import { computed, ref, watch } from 'vue'
import { bountyApi } from '@/api/resources'
import type { ProgramDashboard } from '@/api/bountyTypes'
import { fmtRel } from '@/utils/time'

const props = defineProps<{ programId: number; version?: number }>()

const board = ref<ProgramDashboard | null>(null)

const findings = computed<string>(() => Object.entries(board.value?.findings ?? {}).map(([status, count]) => `${count} ${status.replace('_', ' ')}`).join(' · ') || 'none yet')
const drafts = computed<string>(() => {
  const value = board.value?.drafts ?? {}

  return [value.draft ? `${value.draft} in progress` : '', value.handed_off ? `${value.handed_off} handed off` : ''].filter(Boolean).join(' · ') || 'none'
})

async function load(): Promise<void> {
  board.value = await bountyApi.dashboard(props.programId).catch(() => null)
}

watch(() => [props.programId, props.version], load, { immediate: true })
</script>

<template>
  <section v-if="board" class="p-pdash" aria-label="Program dashboard">
    <div class="p-pdash__cell">
      <span class="p-pdash__label">Scope</span>
      <strong>Version {{ board.scope_version }} · {{ board.scope_items }} items</strong>
      <span v-if="board.last_change && board.last_change_at">Changed {{ fmtRel(new Date(board.last_change_at)) }}: {{ board.last_change.added }} added, {{ board.last_change.removed }} removed, {{ board.last_change.changed }} changed<template v-if="board.pending_review"> · awaiting review</template></span>
      <span v-else-if="board.scope_fetched_at">Unchanged since {{ fmtRel(new Date(board.scope_fetched_at)) }}</span>
      <span v-else>Not fetched yet</span>
    </div>

    <template v-if="board.vault_id">
      <div class="p-pdash__cell" :class="{ 'is-off': board.active_testing === false }">
        <span class="p-pdash__label">Engagement</span>
        <strong>{{ board.active_testing ? 'Active testing on' : 'Active testing off' }}</strong>
        <span v-if="board.paused_reason">{{ board.paused_reason }}</span>
        <span v-else-if="board.starts_on || board.ends_on">Window {{ board.starts_on ?? '…' }} to {{ board.ends_on ?? '…' }}</span>
        <span v-if="board.daily_budget">{{ board.daily_budget.toLocaleString() }} requests a day</span>
      </div>

      <div class="p-pdash__cell">
        <span class="p-pdash__label">Research in {{ board.vault_name }}</span>
        <strong>{{ board.targets }} {{ board.targets === 1 ? 'target' : 'targets' }}</strong>
        <span>Findings: {{ findings }}</span>
        <span>Reports: {{ drafts }}<template v-if="board.last_activity"> · active {{ fmtRel(new Date(board.last_activity)) }}</template></span>
      </div>
    </template>
  </section>
</template>

<style scoped>
.p-pdash {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 10px;
}

.p-pdash__cell {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 14px;
  border-radius: var(--r-2);
  background: var(--surface);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-pdash__cell.is-off {
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--warn) 45%, transparent);
}

.p-pdash__cell strong {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--fg);
}

.p-pdash__label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}
</style>
