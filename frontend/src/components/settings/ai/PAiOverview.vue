<script setup lang="ts">
/**
 * AI & Agents overview: what the module is (two kinds of connection,
 * said once and plainly), the state at a glance (MCP server, external
 * agents online, model providers, approvals waiting, agent calls today)
 * and what to do next: the set-up steps with their state, then anything
 * that needs attention now. Every number comes from the backend.
 */

import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useAiComposer } from '@/composables/useAiComposer'
import { useConnectionsStore } from '@/stores/connections'
import { useMcpSwitchStore } from '@/stores/mcpSwitch'
import { useProvidersStore } from '@/stores/providers'
import { useUiStore } from '@/stores/ui'
import { type NextStep, attentionSteps, setupSteps } from '@/utils/connections/nextSteps'
import type { AiTab } from '@/utils/settingsSections'
import PAiKinds from './PAiKinds.vue'
import PAiStats from './PAiStats.vue'
import './ai.css'

const emit = defineEmits<{ tab: [tab: AiTab] }>()

const connections = useConnectionsStore()
const providers = useProvidersStore()
const mcp = useMcpSwitchStore()
const ui = useUiStore()
const composer = useAiComposer()
const router = useRouter()

const bridgeAgents = computed(() => connections.agents.filter((agent) => agent.connection_type !== 'provider'))
const live = computed(() => connections.tokens.filter((token) => token.status === 'active'))

const state = computed(() => ({
  mcpOn:        mcp.state?.enabled ?? true,
  providers:    providers.items,
  tokens:       connections.tokens,
  bridgeOnline: bridgeAgents.value.filter((agent) => ['connected', 'connecting', 'degraded'].includes(agent.status)).length,
  approvals:    connections.status?.approvals_pending ?? 0,
  waiting:      live.value.filter((token) => !bridgeAgents.value.some((agent) => agent.token_id === token.id)),
}))

const setup = computed<NextStep[]>(() => setupSteps(state.value))
const attention = computed<NextStep[]>(() => attentionSteps(state.value))

/**
 * Do what a step offers.
 */
async function run(step: NextStep): Promise<void> {
  try {
    if (step.action === 'mcp') {
      await mcp.save(!state.value.mcpOn)
    } else if (step.action === 'standard' || step.action === 'bridge') {
      composer.add(step.action)
    } else if (step.action === 'approvals') {
      await router.push('/agent')
    } else if (step.action === 'test' && step.targetId !== undefined) {
      const result = await providers.test(step.targetId)

      ui.notify(result.ok ? `Connected, ${result.model_count} models` : result.message ?? 'Test failed', result.ok ? 'neutral' : 'danger')
    } else {
      emit('tab', 'connections')
    }
  } catch (error) {
    ui.fail(error)
  }
}

onMounted(() => void connections.refresh())
</script>

<template>
  <div class="p-ai-overview">
    <PAiKinds @add="(kind) => composer.add(kind)" />

    <div v-if="connections.status?.dev_mode" class="p-ai-banner is-warn" role="alert">
      <PIcon name="eye" :size="16" />
      <div>
        <strong>Development mode: MCP needs no token</strong>
        <span>The backend runs with <code class="p-conn-mono">PHANTOM_MCP_AUTH=dev</code>, so every MCP request acts with every grant on every vault. Unset it and restart the backend to require tokens.</span>
      </div>
    </div>

    <PAiStats :state="state" @tab="(next) => emit('tab', next)" @approvals="router.push('/agent')" />

    <section class="p-ai-steps" aria-labelledby="p-ai-next">
      <h2 id="p-ai-next" class="p-ai-label">Next steps</h2>

      <ol class="p-ai-steps__list">
        <li v-for="(step, index) in [...attention, ...setup]" :key="step.key" class="p-ai-step" :class="{ 'is-done': step.done, 'is-urgent': !step.done && index < attention.length }">
          <span class="p-ai-step__mark" aria-hidden="true">
            <PIcon v-if="step.done" name="check" :size="13" />
            <template v-else>{{ index + 1 }}</template>
          </span>

          <div class="p-ai-step__text">
            <strong>{{ step.title }}<span v-if="step.done" class="p-ai-visually-hidden"> (done)</span></strong>
            <span>{{ step.text }}</span>
          </div>

          <PButton :variant="step.done ? 'ghost' : 'secondary'" size="sm" :disabled="step.action === 'mcp' && mcp.saving" @click="run(step)">{{ step.label }}</PButton>
        </li>
      </ol>
    </section>

    <p class="p-ai-foot">
      Agents can never change tokens, grants, providers, the MCP server or your privacy policies, whatever they are granted.
      <button type="button" class="p-ai-link" @click="emit('tab', 'access')">See the rules</button>
    </p>
  </div>
</template>
