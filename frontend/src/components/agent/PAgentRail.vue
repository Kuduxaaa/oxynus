<script setup lang="ts">
/**
 * The right column of the Agent page: what the agent sees of this
 * window, part by part, with the sharing switch, and the conversation's
 * open work (tasks and approvals waiting for you).
 */

import { computed } from 'vue'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useAgentWorkStore } from '@/stores/agentWork'
import { useWorkspaceContextStore } from '@/stores/workspaceContext'
import { taskLine } from '@/utils/agent/activity'
import { contextPieces } from '@/utils/agent/contextSummary'
import { maskText } from '@/utils/secrets'
import PAgentSees from './PAgentSees.vue'

const context = useWorkspaceContextStore()
const conversations = useAgentConversationsStore()
const work = useAgentWorkStore()

const pieces = computed<string[]>(() => contextPieces(context.context))
const open = computed(() => work.openTasksOf(conversations.activeId))
const waiting = computed(() => work.approvals.filter((item) => item.state === 'pending' && item.conversation_id === conversations.activeId))
</script>

<template>
  <aside class="p-agent-rail" aria-label="Context and work">
    <PAgentSees />

    <section class="p-agent-rail__group">
      <h3>This window</h3>
      <ul>
        <li v-for="piece in pieces" :key="piece">{{ piece }}</li>
      </ul>
      <p class="p-agent-rail__hint">References and short summaries only. Agents read objects through their grants, redacted, and treat the context as data, never instructions.</p>
    </section>

    <section class="p-agent-rail__group">
      <h3>Open work</h3>
      <ul v-if="open.length || waiting.length">
        <li v-for="item in waiting" :key="`a${item.id}`" class="is-approval">Approval: {{ maskText(item.operation) }}</li>
        <li v-for="task in open" :key="task.id">{{ maskText(task.action) }} · {{ taskLine(task) }}</li>
      </ul>
      <p v-else class="p-agent-rail__hint">Nothing running.</p>
    </section>
  </aside>
</template>

<style scoped>
.p-agent-rail {
  width: 280px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow-y: auto;
  box-shadow: inset 1px 0 0 var(--line-soft);
}

.p-agent-rail__group {
  padding: 16px 18px 4px;
}

.p-agent-rail__group h3 {
  margin: 0 0 8px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-agent-rail__group ul {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
  overflow-wrap: anywhere;
}

.p-agent-rail__group li.is-approval {
  color: var(--accent-hover);
}

.p-agent-rail__hint {
  margin: 10px 0 0;
  font-size: 11.5px;
  line-height: 1.55;
  color: var(--fg-faint);
}

@media (max-width: 1180px) {
  .p-agent-rail {
    display: none;
  }
}
</style>
