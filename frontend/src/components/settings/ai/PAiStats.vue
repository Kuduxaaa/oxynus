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
    { key: 'mcp',       label: 'MCP server',      value: props.state.mcpOn ? 'On' : 'Off', sub: props.state.mcpOn ? 'Agents can connect' : 'Every agent refused', tone: props.state.mcpOn ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'agents',    label: 'External agents', value: String(props.state.bridgeOnline), sub: `online · ${agents} known`, tone: props.state.bridgeOnline ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'providers', label: 'Model providers', value: String(enabled.length), sub: enabled.length ? `${healthy} passed the last test` : 'none enabled', tone: enabled.length && healthy === enabled.length ? 'ok' : 'idle', go: () => emit('tab', 'connections') },
    { key: 'approvals', label: 'Approvals',       value: String(props.state.approvals), sub: props.state.approvals ? 'waiting for you' : 'nothing waiting', tone: props.state.approvals ? 'attn' : 'idle', go: () => emit('approvals') },
    { key: 'calls',     label: 'Agent calls',     value: String(connections.status?.audit_last_24h ?? 0), sub: 'last 24 hours', tone: connections.status?.audit_last_24h ? 'ok' : 'idle', go: () => emit('tab', 'activity') },
  ]
})
</script>

<template>
  <section class="p-ai-stats" aria-label="State at a glance">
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
