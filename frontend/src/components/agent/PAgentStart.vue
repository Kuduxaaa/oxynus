<script setup lang="ts">
/**
 * The start of a new conversation: who it is with, whether the agent
 * can be reached now (messages wait for it otherwise), and what it will
 * see of this window (only how it reads objects, when that is just the
 * Agent page itself).
 */

import { computed } from 'vue'
import { Translation } from 'vue-i18n'
import type { AgentRead } from '@/api/connectionsTypes'
import { t } from '@/i18n'
import { isOnline, protocolLimits } from '@/stores/agentRoster'
import { useWorkspaceContextStore } from '@/stores/workspaceContext'
import { contextPieces, seesOnlyAgent } from '@/utils/agent/contextSummary'
import PAgentMonogram from './PAgentMonogram.vue'

interface Props {
  agent:    AgentRead | undefined
  compact?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  compact: false,
})

const context = useWorkspaceContextStore()

const sees = computed<string>(() => contextPieces(context.context).join(' · '))
const self = computed<boolean>(() => seesOnlyAgent(context.context))
const reachable = computed<boolean>(() => isOnline(props.agent))
</script>

<template>
  <section class="p-start" :class="{ 'is-compact': compact }">
    <PAgentMonogram v-if="agent" :name="agent.display_name" :status="agent.status" :size="compact ? 28 : 36" />
    <h2>{{ agent ? t('agent.start.ask', { name: agent.display_name }) : t('agent.start.title') }}</h2>
    <p v-if="agent && agent.provider">
      {{ t(agent.provider.mode === 'local' ? 'agent.start.providerLocal' : 'agent.start.providerRemote', { model: agent.provider.model ?? t('agent.start.theModel') }) }}
      {{ t('agent.start.providerNote') }}
    </p>
    <p v-else-if="agent">
      {{ reachable ? t('agent.start.connected') : t('agent.start.queued') }}
      {{ t('agent.start.limits', { limits: protocolLimits(agent) }) }}
    </p>
    <Translation v-if="self" keypath="agent.start.seesSelf" tag="p" class="p-start__sees">
      <template #code><code>[[</code></template>
    </Translation>
    <Translation v-else keypath="agent.start.sees" tag="p" class="p-start__sees">
      <template #what><b>{{ sees }}</b></template>
      <template #code><code>[[</code></template>
    </Translation>
  </section>
</template>

<style scoped>
.p-start {
  margin-top: 10vh;
  animation: p-start-in var(--dur-slow) var(--ease-out);
}

.p-start.is-compact {
  margin-top: 24px;
}

.p-start h2 {
  margin: 14px 0 0;
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
}

.p-start.is-compact h2 {
  font-size: 18px;
}

.p-start p {
  margin: 8px 0 0;
  max-width: 560px;
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--fg-subtle);
}

.p-start__sees b {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-start code {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

@keyframes p-start-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .p-start {
    animation: none;
  }
}

@media (max-width: 639.98px) {
  .p-start:not(.is-compact) {
    margin-top: auto;
    padding-bottom: 12px;
  }

  .p-start h2 {
    font-size: 26px;
    line-height: 1.15;
  }

  .p-start p {
    font-size: 14px;
  }
}
</style>
