<script setup lang="ts">
/**
 * Agent sidebar: New conversation and search on top, then the
 * conversations in collapsible groups (Pinned, Recent, Archived on
 * demand) as single-line rows, and the connected agents folded into a
 * compact group at the end (a click starts a conversation with one).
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
import PAgentSideGroup from './PAgentSideGroup.vue'
import './agent-sidebar.css'

const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()
const composer = useAgentComposerStore()

const showPinned = ref<boolean>(true)
const showRecent = ref<boolean>(true)
const showArchived = ref<boolean>(false)
const showAgents = ref<boolean>(false)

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

watch(showArchived, (open) => open && void conversations.loadArchived())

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
      <div class="p-agent-side__top">
        <PNavRow label="New conversation" :active="conversations.activeId === null" @click="startWith()">
          <template #leading><PIcon name="plus" :size="14" /></template>
        </PNavRow>
        <PSearchInput v-model="conversations.search" placeholder="Search conversations" />
      </div>

      <PAgentSideGroup v-if="conversations.pinned.length" v-model:open="showPinned" title="Pinned">
        <PAgentConversationRow v-for="item in conversations.pinned" :key="item.id" :conversation="item" />
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showRecent" title="Recent">
        <PAgentConversationRow v-for="item in conversations.recent" :key="item.id" :conversation="item" />
        <p v-if="conversations.loaded && !conversations.recent.length" class="p-agent-side__none">
          {{ conversations.search ? 'Nothing matches.' : conversations.pinned.length ? 'Everything here is pinned.' : 'None yet in this vault.' }}
        </p>
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showArchived" title="Archived">
        <PAgentConversationRow v-for="item in conversations.archived" :key="item.id" :conversation="item" />
        <p v-if="!conversations.archived.length" class="p-agent-side__none">Nothing archived.</p>
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showAgents" title="Agents" :count="roster.forVault.length" class="p-agent-side__agents">
        <button
          v-for="agent in roster.forVault"
          :key="agent.id"
          type="button"
          class="p-agent-side__agent"
          :title="`New conversation with ${agent.display_name} · ${agent.status} · ${protocolLimits(agent)}`"
          @click="startWith(agent.id)"
        >
          <PAgentMonogram :name="agent.display_name" :status="agent.status" :size="18" />
          <span class="p-agent-side__agent-name">{{ agent.display_name }}</span>
          <span class="p-agent-side__agent-status">{{ agent.status }}</span>
        </button>
        <RouterLink v-if="roster.loaded && !roster.forVault.length" class="p-agent-side__connect" :to="{ path: '/settings', query: { section: 'tokens' } }">
          Connect an agent in Settings
        </RouterLink>
      </PAgentSideGroup>
    </div>
  </PSecondaryNav>
</template>
