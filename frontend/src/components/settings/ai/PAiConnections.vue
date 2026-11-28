<script setup lang="ts">
/**
 * Every AI connection in one list: model providers (Standard AI) and
 * external agents (Bridge), filtered by type, revoked tokens on request.
 * Above it the MCP server switch, which cuts every external agent at
 * once. With nothing configured yet, the two kinds are offered instead.
 */

import { computed, ref } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { useAiComposer } from '@/composables/useAiComposer'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { type ConnectionKind, connectionRows } from '@/utils/connections/unified'
import PConnMcpSwitch from '../connections/PConnMcpSwitch.vue'
import PAiConnRow from './PAiConnRow.vue'
import PAiKinds from './PAiKinds.vue'
import './ai.css'

type Filter = 'all' | ConnectionKind

const connections = useConnectionsStore()
const providers = useProvidersStore()
const composer = useAiComposer()

const filter = ref<Filter>('all')
const withRevoked = ref<boolean>(false)

const all = computed(() => connectionRows(providers.items, connections.tokens, connections.agents, connections.model?.presets ?? [], withRevoked.value))
const rows = computed(() => all.value.filter((row) => filter.value === 'all' || row.kind === filter.value))
const revoked = computed<number>(() => connections.tokens.filter((token) => token.status === 'revoked').length)

const FILTERS = computed(() => [
  { value: 'all' as const, label: `All ${all.value.length}` },
  { value: 'standard' as const, label: `Standard AI ${all.value.filter((row) => row.kind === 'standard').length}` },
  { value: 'bridge' as const, label: `Bridge ${all.value.filter((row) => row.kind === 'bridge').length}` },
])
</script>

<template>
  <div class="p-ai-section">
    <PConnMcpSwitch />

    <div v-if="all.length || revoked" class="p-ai-block">
      <div class="p-ai-toolbar">
        <PSegmented v-model="filter" :options="FILTERS" label="Show" />

        <label v-if="revoked" class="p-conn-field">
          <PToggle v-model="withRevoked" aria-label="Show revoked" />
          Show {{ revoked }} revoked
        </label>
      </div>

      <div v-if="rows.length" class="p-conn-list p-ai-list" role="list" aria-label="Connections">
        <PAiConnRow v-for="row in rows" :key="row.key" :row="row" />
      </div>

      <p v-else class="p-conn-empty">Nothing of this type yet.</p>
    </div>

    <PAiKinds v-else heading="Nothing connected yet" @add="(kind) => composer.add(kind)" />
  </div>
</template>
