<script setup lang="ts">
/**
 * Agent: longer conversations with the agents working in this vault.
 * The sidebar holds conversations and agents, the middle the open
 * conversation (the same one the agent panel shows elsewhere), the right
 * column what the agent sees and the open work. `?conversation=` opens
 * one. The header holds "Let agents navigate" for the open conversation.
 */

import { computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PAgentMonogram from '@/components/agent/PAgentMonogram.vue'
import PAgentRail from '@/components/agent/PAgentRail.vue'
import PAgentSidebar from '@/components/agent/PAgentSidebar.vue'
import PAgentWorkspace from '@/components/agent/PAgentWorkspace.vue'
import PAgentNavigateSwitch from '@/components/uicontrol/PAgentNavigateSwitch.vue'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { protocolLimits, useAgentRosterStore } from '@/stores/agentRoster'

const route = useRoute()
const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()

const agent = computed(() => roster.byId(conversations.agentId))
const title = computed<string>(() => conversations.active?.title ?? 'New conversation')

function openFromRoute(): void {
  const id = Number(route.query.conversation)

  if (Number.isInteger(id) && id > 0) {
    conversations.select(id)
  }
}

onMounted(openFromRoute)
watch(() => route.query.conversation, openFromRoute)
</script>

<template>
  <PAgentSidebar />

  <PMainPanel>
    <div class="p-agent-page">
      <div class="p-agent-page__main">
        <header class="p-agent-page__head">
          <h1>{{ title }}</h1>
          <span v-if="agent" class="p-agent-page__who">
            <PAgentMonogram :name="agent.display_name" :status="agent.status" :size="18" />
            {{ agent.display_name }} · {{ agent.status }} · {{ protocolLimits(agent) }}
          </span>
          <PAgentNavigateSwitch v-if="conversations.active" class="p-agent-page__navigate" :conversation-id="conversations.active.id" />
        </header>

        <PAgentWorkspace />
      </div>

      <PAgentRail />
    </div>
  </PMainPanel>
</template>

<style scoped>
.p-agent-page {
  flex: 1;
  min-height: 0;
  display: flex;
}

.p-agent-page__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.p-agent-page__head {
  flex-shrink: 0;
  display: flex;
  align-items: baseline;
  gap: 14px;
  padding: 18px 28px 14px;
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-agent-page__head h1 {
  margin: 0;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--fg);
}

.p-agent-page__navigate {
  margin-left: auto;
  align-self: center;
}

.p-agent-page__who {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  flex-shrink: 0;
  font-size: 12px;
  color: var(--fg-faint);
}
</style>
