<script setup lang="ts">
/**
 * Activity: the audit trail, newest first, filtered by agent, vault and
 * outcome from one toolbar and paged with "Load older". Each row is one
 * line: outcome, operation, agent, resource and action, vault and time;
 * the error code and object references sit in its tooltip. Arguments
 * and content are never recorded.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import { connectionsApi } from '@/api/resources'
import type { AuditOutcome, AuditQuery, AuditRead } from '@/api/connectionsTypes'
import { useConnectionsStore } from '@/stores/connections'
import { useVaultsStore } from '@/stores/vaults'
import { relative } from '@/utils/connections/expiry'
import './connections.css'
import './activity.css'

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
 * Who acted in a row.
 */
function actor(row: AuditRead): string {
  return row.agent_name ?? (row.actor === 'user' ? 'You' : row.actor === 'dev' ? 'Development mode' : 'Unknown agent')
}

/**
 * The details of a row that do not fit its line.
 */
function details(row: AuditRead): string {
  return [
    row.error_code ? `Error: ${row.error_code}` : '',
    row.object_refs ? Object.entries(row.object_refs).map(([key, value]) => `${key}=${value}`).join(' ') : '',
    row.at ? new Date(row.at).toLocaleString() : '',
  ].filter(Boolean).join('\n')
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
    <div class="p-activity__toolbar" role="toolbar" aria-label="Filter activity">
      <label><span class="p-activity__sr">Agent</span><PSelect v-model="agent" :options="agentOptions" size="sm" /></label>
      <label><span class="p-activity__sr">Vault</span><PSelect v-model="vault" :options="vaultOptions" size="sm" /></label>
      <label><span class="p-activity__sr">Outcome</span><PSelect v-model="outcome" :options="outcomeOptions" size="sm" /></label>
      <PButton class="p-activity__refresh" variant="ghost" size="sm" :disabled="loading" @click="load()">
        <template #icon><PIcon name="refresh" :size="13" /></template>
        Refresh
      </PButton>
    </div>

    <p v-if="error" class="p-conn-error" role="alert">{{ error }} <PButton variant="ghost" size="sm" @click="load()">Retry</PButton></p>

    <ol v-else-if="rows.length" class="p-conn-list p-activity__list" aria-label="Audit trail">
      <li v-for="row in rows" :key="row.id" class="p-activity__row" :title="details(row) || undefined">
        <span class="p-activity__outcome" :class="`is-${row.outcome}`">{{ row.outcome === 'ok' ? 'allowed' : row.outcome }}</span>
        <strong class="p-activity__op">{{ row.operation }}</strong>
        <span class="p-activity__agent">{{ actor(row) }}</span>
        <span class="p-activity__grant">{{ row.resource ? `${row.resource}${row.action ? `.${row.action}` : ''}` : '' }}</span>
        <span class="p-activity__vault">{{ row.vault_id !== null ? vaultName(row.vault_id) : '' }}</span>
        <time :datetime="row.at ?? undefined">{{ relative(row.at) }}</time>
      </li>
    </ol>

    <div v-else-if="loading" class="phantom-skeleton p-conn-loading" role="status" aria-busy="true" aria-label="Loading" />

    <div v-else class="p-conn-empty">
      <strong>Nothing recorded{{ agent || vault || outcome ? ' for these filters' : ' yet' }}</strong>
      <span>Agent calls appear here as soon as a client uses a token.</span>
    </div>

    <p class="p-conn-meta">Every agent tool call, resource read, connection and refusal, and your token changes. Kept for 90 days, at most 20,000 rows.</p>

    <PButton v-if="next !== null && !error" class="p-activity__more" variant="secondary" size="md" :disabled="loading" @click="load(true)">{{ loading ? 'Loading…' : 'Load older' }}</PButton>
  </div>
</template>
