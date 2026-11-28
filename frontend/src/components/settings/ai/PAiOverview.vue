<script setup lang="ts">
/**
 * AI & Agents overview: the state at a glance (MCP server, external
 * agents online, model providers, approvals waiting, agent calls today)
 * and what to do next: the set-up steps with their state, then anything
 * that needs attention now. Choosing between Standard AI and Bridge
 * happens in the Add connection panel. Every number comes from the
 * backend.
 */

import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Translation as I18nT } from 'vue-i18n'
import PIcon from '@/components/atoms/PIcon.vue'
import { useAiComposer } from '@/composables/useAiComposer'
import { t, tn } from '@/i18n'
import { useConnectionsStore } from '@/stores/connections'
import { useMcpSwitchStore } from '@/stores/mcpSwitch'
import { useProvidersStore } from '@/stores/providers'
import { useUiStore } from '@/stores/ui'
import { type NextStep, attentionSteps, setupSteps } from '@/utils/connections/nextSteps'
import type { AiTab } from '@/utils/settingsSections'
import PAiStats from './PAiStats.vue'
import PAiSteps from './PAiSteps.vue'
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
const doneCount = computed<number>(() => setup.value.filter((step) => step.done).length)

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

      ui.notify(result.ok ? tn('ai.overview.testOk', result.model_count) : result.message ?? t('ai.overview.testFailed'), result.ok ? 'neutral' : 'danger')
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
    <div v-if="connections.status?.dev_mode" class="p-ai-banner is-warn" role="alert">
      <PIcon name="eye" :size="16" />
      <div>
        <strong>{{ t('ai.overview.devTitle') }}</strong>
        <I18nT keypath="ai.overview.devText" tag="span" scope="global">
          <template #env><code class="p-conn-mono">PHANTOM_MCP_AUTH=dev</code></template>
        </I18nT>
      </div>
    </div>

    <PAiStats :state="state" @tab="(next) => emit('tab', next)" @approvals="router.push('/agent')" />

    <section v-if="attention.length" class="p-ai-block" aria-labelledby="p-ai-attention">
      <header class="p-ai-block__head">
        <h2 id="p-ai-attention" class="p-ai-label">{{ t('ai.overview.needsYou') }}</h2>
      </header>

      <PAiSteps :steps="attention" urgent @run="run" />
    </section>

    <section class="p-ai-block" aria-labelledby="p-ai-next">
      <header class="p-ai-block__head">
        <h2 id="p-ai-next" class="p-ai-label">{{ t('ai.overview.nextSteps') }}</h2>
        <small>{{ t('ai.overview.setUp', { done: doneCount, total: setup.length }) }}</small>
      </header>

      <PAiSteps :steps="setup" :busy-key="mcp.saving ? 'mcp' : null" @run="run" />
    </section>

    <p class="p-ai-foot">
      {{ t('ai.overview.foot') }}
      <button type="button" class="p-ai-link" @click="emit('tab', 'access')">{{ t('ai.overview.seeRules') }}</button>
    </p>
  </div>
</template>
