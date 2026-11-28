/**
 * The agents a conversation can be held with: those registered through
 * Settings → Connections, with their status from real activity
 * (`agent.status` and `agent.updated` on the WebSocket refresh it).
 * Each agent says honestly what its protocol can do: a Bridge client
 * receives messages as they arrive, an MCP-only client checks its inbox.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { connectionsApi } from '@/api/resources'
import { realtime } from '@/api/realtime'
import type { AgentRead } from '@/api/connectionsTypes'
import { useVaultsStore } from './vaults'

const ONLINE = ['connected', 'connecting', 'degraded']

/**
 * Whether an agent is reachable now.
 */
export function isOnline(agent: AgentRead | undefined): boolean {
  return Boolean(agent && ONLINE.includes(agent.status))
}

/**
 * What the agent's protocol lets it do with a conversation, in words.
 */
export function protocolLimits(agent: AgentRead): string {
  if (agent.connection_type === 'provider') {
    return `Model provider (${agent.provider?.mode ?? 'remote'}): streamed replies, functions you approve`
  }

  if (agent.connection_type !== 'bridge') {
    return 'MCP only: checks for messages'
  }

  const declared = agent.declared_capabilities.bridge
  const streams = Array.isArray(declared) && declared.includes('streaming')

  return streams ? 'Bridge: live messages, streamed replies' : 'Bridge: live messages'
}

export const useAgentRosterStore = defineStore('agentRoster', () => {
  const agents = ref<AgentRead[]>([])
  const loaded = ref<boolean>(false)
  const error = ref<string | null>(null)

  const vaults = useVaultsStore()

  const forVault = computed<AgentRead[]>(() => agents.value.filter((agent) => {
    return agent.status !== 'revoked' && (agent.all_vaults || (vaults.activeId !== null && agent.vault_ids.includes(vaults.activeId)))
  }))

  const anyOnline = computed<boolean>(() => forVault.value.some(isOnline))

  /**
   * Read the agents.
   */
  async function load(): Promise<void> {
    try {
      agents.value = await connectionsApi.agents()
      error.value = null
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : 'Could not load agents'
    } finally {
      loaded.value = true
    }
  }

  /**
   * One agent by its public id.
   */
  function byId(id: string | null | undefined): AgentRead | undefined {
    return id ? agents.value.find((agent) => agent.id === id) : undefined
  }

  /**
   * Apply a status change at once, then re-read the details.
   */
  function onStatus(agentId: unknown, status: unknown): void {
    const agent = typeof agentId === 'string' ? byId(agentId) : undefined

    if (agent && typeof status === 'string') {
      agent.status = status as AgentRead['status']
    }

    if (loaded.value) {
      void load()
    }
  }

  realtime.on('agent.status', (message) => onStatus(message.data?.agent_id, message.data?.status))

  for (const event of ['agent.updated', 'agent.token.updated', 'agent.token.revoked']) {
    realtime.on(event, () => loaded.value && void load())
  }

  return { agents, loaded, error, forVault, anyOnline, load, byId }
})
