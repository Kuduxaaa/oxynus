<script setup lang="ts">
/**
 * The state of AI access at a glance: the MCP server, external agents
 * online, model providers ready, calls waiting for approval and agent
 * calls of the last 24 hours. Each tile opens where that number lives.
 * The dot means something: green when it is on or working, muted when
 * it is off or zero, vermillion when calls wait for the user.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { t } from '@/i18n'
import { formatNumber } from '@/i18n/format'
import { useConnectionsStore } from '@/stores/connections'
import type { OverviewState } from '@/utils/connections/nextSteps'
import type { AiTab } from '@/utils/settingsSections'
import './ai.css'

interface Props {
  state: OverviewState
}

const props = defineProps<Props>()

const emit = defineEmits<{ tab: [tab: AiTab]; approvals: [] }>()

const connections = useConnectionsStore()

interface Tile {
  key:   string
  label: string
  value: string
  sub:   string
  tone:  'ok' | 'idle' | 'attn'
  go:    () => void
}

const tiles = computed<Tile[]>(() => {
  const enabled = props.state.providers.filter((provider) => provider.enabled)
  const healthy = enabled.filter((provider) => provider.last_test.ok === true).length
  const agents = connections.agents.filter((agent) => agent.connection_type !== 'provider').length

  return [
    { key: 'mcp',       label: t('ai.stats.mcp'),       value: props.state.mcpOn ? t('common.states.on') : t('common.states.off'), sub: props.state.mcpOn ? t('ai.stats.mcpOn') : t('ai.stats.mcpOff'), tone: props.state.mcpOn ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'agents',    label: t('ai.stats.agents'),    value: formatNumber(props.state.bridgeOnline), sub: t('ai.stats.agentsSub', { known: formatNumber(agents) }), tone: props.state.bridgeOnline ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'providers', label: t('ai.stats.providers'), value: formatNumber(enabled.length), sub: enabled.length ? t('ai.stats.providersOk', { healthy: formatNumber(healthy) }) : t('ai.stats.providersNone'), tone: enabled.length && healthy === enabled.length ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'approvals', label: t('ai.stats.approvals'), value: formatNumber(props.state.approvals), sub: props.state.approvals ? t('ai.stats.waiting') : t('ai.stats.nothing'), tone: props.state.approvals ? 'attn' : 'idle', go: () => emit('approvals') },
    { key: 'calls',     label: t('ai.stats.calls'),     value: formatNumber(connections.status?.audit_last_24h ?? 0), sub: t('ai.stats.callsSub'), tone: connections.status?.audit_last_24h ? 'ok' : 'idle', go: () => emit('tab', 'activity') },
  ]
})
</script>

<template>
  <section class="p-ai-stats" :aria-label="t('ai.stats.label')">
    <div class="p-ai-stats__grid">
      <button v-for="tile in tiles" :key="tile.key" type="button" class="p-ai-stat" :class="`is-${tile.tone}`" @click="tile.go()">
        <span class="p-ai-stat__label"><i aria-hidden="true" />{{ tile.label }}</span>
        <strong class="p-ai-stat__value">{{ tile.value }}</strong>
        <small class="p-ai-stat__sub">{{ tile.sub }}</small>
        <PIcon class="p-ai-stat__go" name="arrow-right" :size="13" aria-hidden="true" />
      </button>
    </div>
  </section>
</template>
