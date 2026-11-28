<script setup lang="ts">
/**
 * Agent sidebar: a new conversation (with the agent chosen below),
 * search, the pinned conversations, the vault's conversations by
 * recency, the archived ones on demand, and the connected agents with
 * their status and what their protocol can do.
 */

import { computed, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { protocolLimits, useAgentRosterStore } from '@/stores/agentRoster'
import PAgentConversationRow from './PAgentConversationRow.vue'
import PAgentMonogram from './PAgentMonogram.vue'
import './agent-sidebar.css'

const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()
const composer = useAgentComposerStore()

const showArchived = ref<boolean>(false)

const footer = computed<string>(() => `${conversations.items.length} ${conversations.items.length === 1 ? 'conversation' : 'conversations'}`)

let timer: number | undefined

watch(() => conversations.search, () => {
  window.clearTimeout(timer)
  timer = window.setTimeout(() => {
    void conversations.load()

    if (showArchived.value) {
      void conversations.loadArchived()
    }
  }, 250)
})

function toggleArchived(): void {
  showArchived.value = !showArchived.value

  if (showArchived.value) {
    void conversations.loadArchived()
  }
}

function startWith(agentId: string | null = null): void {
  conversations.startNew(agentId)
  composer.focusTick += 1
}
</script>

<template>
  <PSecondaryNav title="Agent" :footer="footer">
    <template #action>
      <button type="button" class="p-agent-side__new" aria-label="New conversation" title="New conversation" @click="startWith()">
        <PIcon name="plus" :size="14" />
      </button>
    </template>

    <div class="p-agent-side">
      <PSearchInput v-model="conversations.search" placeholder="Search conversations" />

      <PNavRow label="New conversation" :active="conversations.activeId === null" @click="startWith()">
        <template #leading><PIcon name="plus" :size="14" /></template>
      </PNavRow>

      <section v-if="conversations.pinned.length" aria-label="Pinned">
        <h3 class="p-agent-side__title">Pinned</h3>
        <PAgentConversationRow v-for="item in conversations.pinned" :key="item.id" :conversation="item" />
      </section>

      <section aria-label="Conversations">
        <h3 class="p-agent-side__title">Conversations</h3>
        <PAgentConversationRow v-for="item in conversations.recent" :key="item.id" :conversation="item" />
        <p v-if="conversations.loaded && !conversations.items.length" class="p-agent-side__none">
          {{ conversations.search ? 'Nothing matches.' : 'None yet in this vault.' }}
        </p>
      </section>

      <section aria-label="Archived">
        <button type="button" class="p-agent-side__toggle" :aria-expanded="showArchived" @click="toggleArchived">
          <PIcon name="arrow-right" :size="11" :class="{ 'is-open': showArchived }" />
          Archived
        </button>
        <template v-if="showArchived">
          <PAgentConversationRow v-for="item in conversations.archived" :key="item.id" :conversation="item" />
          <p v-if="!conversations.archived.length" class="p-agent-side__none">Nothing archived.</p>
        </template>
      </section>

      <section class="p-agent-side__agents" aria-label="Connected agents">
        <h3 class="p-agent-side__title">Agents</h3>
        <button v-for="agent in roster.forVault" :key="agent.id" type="button" class="p-agent-side__agent" :title="`New conversation with ${agent.display_name}`" @click="startWith(agent.id)">
          <PAgentMonogram :name="agent.display_name" :status="agent.status" :size="22" />
          <span class="p-agent-side__agent-body">
            <strong>{{ agent.display_name }}</strong>
            <span>{{ agent.status }} · {{ protocolLimits(agent) }}</span>
          </span>
        </button>
        <RouterLink v-if="roster.loaded && !roster.forVault.length" class="p-agent-side__connect" :to="{ path: '/settings', query: { section: 'tokens' } }">
          Connect an agent in Settings
        </RouterLink>
      </section>
    </div>
  </PSecondaryNav>
</template>
