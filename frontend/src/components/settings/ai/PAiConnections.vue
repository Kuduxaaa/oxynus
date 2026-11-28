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
import { t } from '@/i18n'
import { formatNumber } from '@/i18n/format'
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
  { value: 'all' as const,      label: t('ai.connections.all', { count: formatNumber(all.value.length) }) },
  { value: 'standard' as const, label: t('ai.connections.standard', { count: formatNumber(all.value.filter((row) => row.kind === 'standard').length) }) },
  { value: 'bridge' as const,   label: t('ai.connections.bridge', { count: formatNumber(all.value.filter((row) => row.kind === 'bridge').length) }) },
])
</script>

<template>
  <div class="p-ai-section">
    <PConnMcpSwitch />

    <div v-if="all.length || revoked" class="p-ai-block">
      <div class="p-ai-toolbar">
        <PSegmented v-model="filter" :options="FILTERS" :label="t('ai.connections.show')" />

        <label v-if="revoked" class="p-conn-field">
          <PToggle v-model="withRevoked" :aria-label="t('ai.connections.showRevoked')" />
          {{ t('ai.connections.revokedCount', { count: formatNumber(revoked) }) }}
        </label>
      </div>

      <div v-if="rows.length" class="p-conn-list p-ai-list" role="list" :aria-label="t('ai.connections.list')">
        <PAiConnRow v-for="row in rows" :key="row.key" :row="row" />
      </div>

      <p v-else class="p-conn-empty">{{ t('ai.connections.emptyType') }}</p>
    </div>

    <PAiKinds v-else :heading="t('ai.kinds.empty')" @add="(kind) => composer.add(kind)" />
  </div>
</template>
