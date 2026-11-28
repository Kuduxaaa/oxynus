<script setup lang="ts">
/**
 * Activity: the audit trail, newest first, filtered by agent, vault and
 * outcome and paged with "Load older". Rows name the operation, grant,
 * vault and outcome; arguments and content are never recorded.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import { connectionsApi } from '@/api/resources'
import type { AuditOutcome, AuditQuery, AuditRead } from '@/api/connectionsTypes'
import { useConnectionsStore } from '@/stores/connections'
import { useVaultsStore } from '@/stores/vaults'
import { relative } from '@/utils/connections/expiry'
import './connections.css'

const connections = useConnectionsStore()
const vaults = useVaultsStore()

const agent = ref<string>('')
const vault = ref<string>('')
const outcome = ref<string>('')
const rows = ref<AuditRead[]>([])
const next = ref<number | null>(null)
const loading = ref<boolean>(false)
const error = ref<string | null>(null)

const agentOptions = computed(() => [{ value: '', label: 'All agents' }, ...connections.agents.map((item) => ({ value: item.id, label: item.display_name }))])
const vaultOptions = computed(() => [{ value: '', label: 'All vaults' }, ...vaults.items.map((item) => ({ value: String(item.id), label: item.name }))])
const outcomeOptions = [
  { value: '',       label: 'Any outcome' },
  { value: 'ok',     label: 'Allowed' },
  { value: 'denied', label: 'Denied' },
  { value: 'error',  label: 'Failed' },
]

/**
 * Load the first page, or the next older one.
 */
async function load(more = false): Promise<void> {
  loading.value = true

  const query: AuditQuery = {
    agent_id: agent.value || undefined,
    vault_id: vault.value ? Number(vault.value) : undefined,
    outcome:  (outcome.value || undefined) as AuditOutcome | undefined,
    before:   more ? next.value ?? undefined : undefined,
    limit:    50,
  }

  try {
    const page = await connectionsApi.activity(query)

    rows.value = more ? [...rows.value, ...page.items] : page.items
    next.value = page.next_before
    error.value = null
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : 'Could not load the activity'
  } finally {
    loading.value = false
  }
}

/**
 * The vault name of a row.
 */
function vaultName(id: number | null): string {
  return id === null ? '' : vaults.items.find((item) => item.id === id)?.name ?? `Vault ${id}`
}

watch([agent, vault, outcome], () => void load())

onMounted(() => void load())
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>Activity</h2>
        <p>Every agent tool call, resource read, connection and refusal, and your token changes. Kept for 90 days, at most 20,000 rows.</p>
      </div>
      <PButton variant="ghost" size="md" :disabled="loading" @click="load()">Refresh</PButton>
    </header>

    <div class="p-activity__filters">
      <label class="p-conn-field"><span>Agent</span><PSelect v-model="agent" :options="agentOptions" size="sm" /></label>
      <label class="p-conn-field"><span>Vault</span><PSelect v-model="vault" :options="vaultOptions" size="sm" /></label>
      <label class="p-conn-field"><span>Outcome</span><PSelect v-model="outcome" :options="outcomeOptions" size="sm" /></label>
    </div>

    <p v-if="error" class="p-conn-error" role="alert">{{ error }} <PButton variant="ghost" size="sm" @click="load()">Retry</PButton></p>

    <ol v-else-if="rows.length" class="p-conn-list p-activity__list" aria-label="Audit trail">
      <li v-for="row in rows" :key="row.id" class="p-activity__row">
        <span class="p-activity__outcome" :class="`is-${row.outcome}`">{{ row.outcome === 'ok' ? 'allowed' : row.outcome }}</span>
        <div class="p-activity__main">
          <strong class="p-conn-mono">{{ row.operation }}</strong>
          <div class="p-conn-meta">
            <span><b>{{ row.agent_name ?? (row.actor === 'user' ? 'You' : row.actor === 'dev' ? 'Development mode' : 'Unknown agent') }}</b></span>
            <span v-if="row.resource">{{ row.resource }}{{ row.action ? `.${row.action}` : '' }}</span>
            <span v-if="row.vault_id !== null">{{ vaultName(row.vault_id) }}</span>
            <span v-if="row.error_code" class="p-conn-mono">{{ row.error_code }}</span>
            <span v-if="row.object_refs" class="p-conn-mono">{{ Object.entries(row.object_refs).map(([key, value]) => `${key}=${value}`).join(' ') }}</span>
          </div>
        </div>
        <time :datetime="row.at ?? undefined">{{ relative(row.at) }}</time>
      </li>
    </ol>

    <div v-else-if="loading" class="phantom-skeleton p-conn-loading" role="status" aria-busy="true" aria-label="Loading" />

    <div v-else class="p-conn-empty">
      <strong>Nothing recorded{{ agent || vault || outcome ? ' for these filters' : ' yet' }}</strong>
      <span>Agent calls appear here as soon as a client uses a token.</span>
    </div>

    <PButton v-if="next !== null && !error" variant="secondary" size="md" :disabled="loading" @click="load(true)">{{ loading ? 'Loading…' : 'Load older' }}</PButton>
  </div>
</template>

<style scoped>
.p-activity__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.p-activity__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-activity__row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
}

.p-activity__outcome {
  width: 58px;
  flex-shrink: 0;
  font-size: 11px;
  font-weight: 600;
  color: var(--ok);
}

.p-activity__outcome.is-denied {
  color: var(--warn);
}

.p-activity__outcome.is-error {
  color: var(--err);
}

.p-activity__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.p-activity__main strong {
  font-size: 12.5px;
  font-weight: 500;
}

.p-activity__row time {
  flex-shrink: 0;
  font-size: 11.5px;
  color: var(--fg-faint);
}
</style>
