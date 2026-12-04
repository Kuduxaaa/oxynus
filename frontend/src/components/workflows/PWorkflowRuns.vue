<script setup lang="ts">
/**
 * Runs of the open workflow, newest first, and the chosen run's log.
 * A run waiting on a step offers Approve; a failed or cancelled one
 * offers Resume, which continues from its first unfinished step; a live
 * one offers Cancel. Every run has the same actions on right click.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { workflowsApi } from '@/api/resources'
import type { WorkflowRun } from '@/api/workflowTypes'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { useWorkflowsStore } from '@/stores/workflows'
import { onMenuKey } from '@/utils/menuKey'
import { runMenu, type RunAction } from '@/utils/menus/workflow'
import { fmtRel } from '@/utils/time'

const emit = defineEmits<{ focus: [run: WorkflowRun | null] }>()

const LABEL: Record<WorkflowRun['status'], string> = {
  queued: 'Queued', running: 'Running', awaiting_approval: 'Waits for you', succeeded: 'Succeeded', failed: 'Failed', cancelled: 'Cancelled',
}

const store = useWorkflowsStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const chosenId = ref<number | null>(null)
const chosen = computed<WorkflowRun | undefined>(() => store.runs.find((run) => run.id === chosenId.value) ?? store.runs[0])

watch(chosen, (run) => emit('focus', run ?? null), { immediate: true })

async function act(action: RunAction, run: WorkflowRun): Promise<void> {
  const vaultId = vaults.activeId

  if (vaultId === null) {
    return
  }

  try {
    const call = { approve: workflowsApi.approve, cancel: workflowsApi.cancel, resume: workflowsApi.resume }[action]

    store.upsertRun(await call(vaultId, run.id))
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <section class="p-wfr" aria-label="Runs">
    <ul v-if="store.runs.length" class="p-wfr__list">
      <li v-for="run in store.runs" :key="run.id">
        <ContextMenu :modal="false">
          <ContextMenuTrigger as-child>
            <button type="button" class="p-wfr__row" :aria-pressed="chosen?.id === run.id" :data-status="run.status" @click="chosenId = run.id" @keydown="onMenuKey">
              <span class="p-wfr__dot" aria-hidden="true" />
              <strong>{{ LABEL[run.status] }}{{ run.dry_run ? ' · dry run' : '' }}</strong>
              <small>#{{ run.id }} · v{{ run.version }} · {{ run.trigger }} · {{ fmtRel(new Date(run.created_at)) }}</small>
            </button>
          </ContextMenuTrigger>
          <PObjectMenu :items="runMenu(run)" :label="`Run #${run.id}`" @pick="(action: RunAction) => act(action, run)" />
        </ContextMenu>
      </li>
    </ul>
    <p v-else class="p-wfr__empty">No runs yet. Run it, or try a dry run first: it changes nothing.</p>

    <div v-if="chosen" class="p-wfr__detail">
      <div class="p-wfr__actions">
        <PButton v-if="chosen.status === 'awaiting_approval'" size="sm" variant="accent" @click="act('approve', chosen)">Approve the waiting step</PButton>
        <PButton v-if="['failed', 'cancelled'].includes(chosen.status)" size="sm" @click="act('resume', chosen)">Resume</PButton>
        <PButton v-if="['queued', 'running', 'awaiting_approval'].includes(chosen.status)" size="sm" variant="ghost" @click="act('cancel', chosen)">Cancel</PButton>
        <span v-if="chosen.error" class="p-wfr__error">{{ chosen.error }}</span>
      </div>

      <ol class="p-wfr__log" aria-label="Run log">
        <li v-for="(entry, index) in chosen.log" :key="index" :data-level="entry.level">
          <time>{{ new Date(entry.at).toLocaleTimeString() }}</time>
          <code v-if="entry.step">{{ entry.step }}</code>
          <span>{{ entry.message }}</span>
        </li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
.p-wfr {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 14px;
  min-height: 0;
}

.p-wfr__list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: 260px;
  margin: 0;
  padding: 0;
  overflow: auto;
  list-style: none;
}

.p-wfr__row {
  display: grid;
  grid-template-columns: 10px 1fr;
  gap: 2px 8px;
  align-items: center;
  width: 100%;
  padding: 7px 10px;
  border-radius: var(--r-2);
  text-align: left;
}

.p-wfr__row:hover,
.p-wfr__row[aria-pressed='true'] {
  background: var(--surface-2);
}

.p-wfr__row strong {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg);
}

.p-wfr__row small {
  grid-column: 2;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-wfr__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--fg-faint);
}

[data-status='succeeded'] .p-wfr__dot { background: var(--success, #6fa86a); }
[data-status='failed'] .p-wfr__dot { background: var(--danger, #d4655a); }
[data-status='awaiting_approval'] .p-wfr__dot { background: var(--warning, #d9a441); }
[data-status='running'] .p-wfr__dot { background: var(--accent); }

.p-wfr__empty {
  grid-column: 1 / -1;
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-wfr__detail {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.p-wfr__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-wfr__error {
  font-size: 12px;
  color: var(--danger-text, var(--fg));
}

.p-wfr__log {
  max-height: 220px;
  margin: 0;
  padding: 10px 12px;
  overflow: auto;
  border-radius: var(--r-2);
  background: var(--surface-1);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-mono);
  font-size: 11.5px;
  list-style: none;
}

.p-wfr__log li {
  display: flex;
  gap: 8px;
  line-height: 1.7;
  color: var(--fg-muted);
}

.p-wfr__log time {
  color: var(--fg-faint);
}

.p-wfr__log code {
  color: var(--accent-text, var(--fg));
}

.p-wfr__log [data-level='error'] span {
  color: var(--danger-text, var(--fg));
}

.p-wfr__log [data-level='warning'] span {
  color: var(--warning-text, var(--fg));
}

@media (max-width: 899.98px) {
  .p-wfr {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
