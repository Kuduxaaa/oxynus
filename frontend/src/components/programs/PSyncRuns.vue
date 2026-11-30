<script setup lang="ts">
/**
 * The record of an account's reads from its platform, in a side panel:
 * each program sync, scope refresh and report sync, newest first, with
 * how it ended (ok, partial: a later page failed and nothing was marked
 * unlisted, or failed with the platform's error code), what it found,
 * whether the schedule or you started it, and values the platform sent
 * that Phantom does not know yet (a sign its API changed).
 */

import { ref, watch } from 'vue'
import PTableStatus from '@/components/table/PTableStatus.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import { bountyApi } from '@/api/resources'
import type { BountyAccount, SyncRun } from '@/api/bountyTypes'
import { fmtRel } from '@/utils/time'

const props = defineProps<{ account: BountyAccount }>()

const open = defineModel<boolean>('open', { required: true })

const runs = ref<SyncRun[]>([])
const loading = ref<boolean>(false)
const error = ref<string | null>(null)

const KIND = { programs: 'Program sync', scope: 'Scope refresh', reports: 'Report sync' } as const

function counts(run: SyncRun): string {
  return Object.entries(run.counts).map(([key, value]) => `${value} ${key.replace('_', ' ')}`).join(' · ')
}

async function load(): Promise<void> {
  loading.value = true

  try {
    runs.value = await bountyApi.runs(props.account.id)
    error.value = null
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : String(failure)
  } finally {
    loading.value = false
  }
}

watch(open, (value) => value && load(), { immediate: true })
</script>

<template>
  <PComposer v-model:open="open" :title="`Sync record · ${account.label}`" description="Every read from the platform with this account, newest first." icon="clock">
    <PTableStatus :loading="loading" :count="runs.length" :error="error" empty-title="Nothing read yet" empty-hint="Sync the account or refresh a program's scope." @retry="load">
      <ol class="p-runs">
        <li v-for="run in runs" :key="run.id" class="p-runs__row" :class="`is-${run.outcome}`">
          <span class="p-runs__dot" aria-hidden="true" />
          <div class="p-runs__main">
            <strong>{{ KIND[run.kind] }}<template v-if="run.trigger === 'schedule'"> · scheduled</template></strong>
            <span class="p-runs__meta">{{ fmtRel(new Date(run.finished_at)) }} · {{ run.outcome }}<template v-if="counts(run)"> · {{ counts(run) }}</template></span>
            <span v-if="run.error" class="p-runs__error">{{ run.error_code }}: {{ run.error }}</span>
            <span v-if="run.drift.length" class="p-runs__drift">Unknown values from the platform: {{ run.drift.join(', ') }}</span>
          </div>
        </li>
      </ol>
    </PTableStatus>
  </PComposer>
</template>

<style scoped>
.p-runs {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-runs__row {
  display: flex;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--r-2);
}

.p-runs__row:hover {
  background: var(--hover);
}

.p-runs__dot {
  flex-shrink: 0;
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
  background: var(--ok);
}

.p-runs__row.is-partial .p-runs__dot {
  background: var(--warn);
}

.p-runs__row.is-failed .p-runs__dot {
  background: var(--err);
}

.p-runs__main {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 13px;
}

.p-runs__main strong {
  font-weight: 500;
  color: var(--fg);
}

.p-runs__meta {
  font-size: 12px;
  color: var(--fg-muted);
}

.p-runs__error {
  font-size: 12px;
  color: var(--err);
}

.p-runs__drift {
  font-size: 12px;
  color: var(--warn);
}
</style>
