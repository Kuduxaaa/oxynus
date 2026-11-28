<script setup lang="ts">
/**
 * External agents: every client that has talked to Phantom with a token,
 * most recently seen first. An agent appears only after a real request,
 * never because a token exists.
 */

import { useConnectionsStore } from '@/stores/connections'
import { useUiStore } from '@/stores/ui'
import PConnAgentCard from './PConnAgentCard.vue'
import './connections.css'

const connections = useConnectionsStore()
const ui = useUiStore()

/**
 * Run an agent action and report failures.
 */
async function run(action: Promise<void>): Promise<void> {
  try {
    await action
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>External agents</h2>
        <p>Identity comes from the token and the client name it gave in <code class="p-conn-mono">initialize</code>. What a client declares is shown apart from what its token grants.</p>
      </div>
    </header>

    <div v-if="connections.agents.length" class="p-conn-list" aria-label="Agents">
      <PConnAgentCard
        v-for="agent in connections.agents"
        :key="agent.id"
        :agent="agent"
        :presets="connections.model?.presets ?? []"
        @rename="(name) => run(connections.rename(agent.id, name))"
        @disconnect="run(connections.disconnect(agent.id))"
      />
    </div>

    <div v-else class="p-conn-empty">
      <strong>No agent has connected yet</strong>
      <span>An agent shows up here after its first MCP request with a valid token. Plain MCP clients can call tools and read resources; conversations and tasks arrive with the Agent Bridge in a later phase.</span>
    </div>
  </div>
</template>
