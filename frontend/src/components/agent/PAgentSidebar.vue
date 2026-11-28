<script setup lang="ts">
/**
 * Agent sidebar: one New conversation row (the only way to start one
 * here, so the heading carries no second + button) and search on top,
 * then the conversations in collapsible groups (Pinned, Recent,
 * Archived on demand) as single-line rows, and the connected agents
 * folded into a compact group at the end (a click starts a
 * conversation with one).
 */

import { computed, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { t, tn } from '@/i18n'
import { protocolLimits, statusLabel, useAgentRosterStore } from '@/stores/agentRoster'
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

const footer = computed<string>(() => tn('agent.sidebar.footer', conversations.items.length))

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
  <PSecondaryNav :title="t('agent.sidebar.title')" :footer="footer">
    <div class="p-agent-side">
      <div class="p-agent-side__top">
        <PNavRow :label="t('agent.sidebar.newConversation')" :active="conversations.activeId === null" @click="startWith()">
          <template #leading><PIcon name="plus" :size="14" /></template>
        </PNavRow>
        <PSearchInput v-model="conversations.search" :placeholder="t('agent.sidebar.search')" />
      </div>

      <PAgentSideGroup v-if="conversations.pinned.length" v-model:open="showPinned" :title="t('agent.sidebar.pinned')">
        <PAgentConversationRow v-for="item in conversations.pinned" :key="item.id" :conversation="item" />
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showRecent" :title="t('agent.sidebar.recent')">
        <PAgentConversationRow v-for="item in conversations.recent" :key="item.id" :conversation="item" />
        <p v-if="conversations.loaded && !conversations.recent.length" class="p-agent-side__none">
          {{ conversations.search ? t('agent.sidebar.nothingMatches') : conversations.pinned.length ? t('agent.sidebar.allPinned') : t('agent.sidebar.noneYet') }}
        </p>
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showArchived" :title="t('agent.sidebar.archived')">
        <PAgentConversationRow v-for="item in conversations.archived" :key="item.id" :conversation="item" />
        <p v-if="!conversations.archived.length" class="p-agent-side__none">{{ t('agent.sidebar.nothingArchived') }}</p>
      </PAgentSideGroup>

      <PAgentSideGroup v-model:open="showAgents" :title="t('agent.sidebar.agents')" :count="roster.forVault.length" class="p-agent-side__agents">
        <button
          v-for="agent in roster.forVault"
          :key="agent.id"
          type="button"
          class="p-agent-side__agent"
          :title="t('agent.sidebar.newWith', { name: agent.display_name, status: statusLabel(agent.status), limits: protocolLimits(agent) })"
          @click="startWith(agent.id)"
        >
          <PAgentMonogram :name="agent.display_name" :status="agent.status" :size="18" />
          <span class="p-agent-side__agent-name">{{ agent.display_name }}</span>
          <span class="p-agent-side__agent-status">{{ statusLabel(agent.status) }}</span>
        </button>
        <RouterLink v-if="roster.loaded && !roster.forVault.length" class="p-agent-side__connect" :to="{ path: '/settings', query: { section: 'tokens' } }">
          {{ t('agent.sidebar.connect') }}
        </RouterLink>
      </PAgentSideGroup>
    </div>
  </PSecondaryNav>
</template>
