<script setup lang="ts">
/**
 * The Agent page's header: the conversation title on the left (renamed
 * in place from the ⋯ menu), then one faint line of what the agent sees
 * of this window (left out while that is only this page), and on the right only quiet controls: the token budget of a
 * provider conversation when one is set, open work when
 * there is some, the skills the agent loaded once it loaded one, the agent as a status chip (dot and name; its protocol
 * limits in the title), the labelled Sharing and Navigate chips the
 * panel uses, and ⋯ with Rename, Pin and Archive.
 */

import { computed, nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { DropdownMenu, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import PAgentNavigateSwitch from '@/components/uicontrol/PAgentNavigateSwitch.vue'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { t } from '@/i18n'
import { protocolLimits, statusLabel, useAgentRosterStore } from '@/stores/agentRoster'
import { conversationMenu, type ConversationAction } from '@/utils/menus/conversation'
import PAgentBudget from './PAgentBudget.vue'
import PAgentEvidencePanel from './PAgentEvidencePanel.vue'
import PAgentOpenWork from './PAgentOpenWork.vue'
import PAgentSkillsUsed from './PAgentSkillsUsed.vue'
import PAgentSees from './PAgentSees.vue'
import './agent-page-head.css'

const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()

const editing = ref<boolean>(false)
const name = ref<string>('')
const field = ref<HTMLInputElement | null>(null)

const agent = computed(() => roster.byId(conversations.agentId))
const title = computed<string>(() => conversations.active?.title ?? t('agent.conversation.untitled'))
const tone = computed<string>(() => (agent.value?.status === 'connected' ? 'is-on' : ['connecting', 'degraded'].includes(agent.value?.status ?? '') ? 'is-warn' : 'is-off'))

/**
 * Show the title field, focused once the ⋯ menu has let go of focus.
 */
async function rename(): Promise<void> {
  name.value = title.value
  editing.value = true

  await nextTick()
  window.setTimeout(() => field.value?.select(), 0)
}

function commit(): void {
  const active = conversations.active
  const next = name.value.trim()

  editing.value = false

  if (active && next && next !== active.title) {
    void conversations.update(active.id, { title: next })
  }
}

function run(action: ConversationAction): void {
  const active = conversations.active

  if (!active) {
    return
  }

  switch (action) {
    case 'rename':  void rename(); break
    case 'pin':     void conversations.update(active.id, { pinned: !active.pinned }); break
    case 'archive': void conversations.update(active.id, { archived: !active.archived_at }); break
  }
}
</script>

<template>
  <header class="p-agent-head">
    <input
      v-if="editing"
      ref="field"
      v-model="name"
      class="p-agent-head__rename"
      :aria-label="t('agent.conversation.titleField')"
      maxlength="200"
      @keydown.enter.prevent="commit"
      @keydown.esc.prevent="editing = false"
      @blur="commit"
    />
    <h1 v-else class="p-agent-head__title" :title="title">{{ title }}</h1>

    <PAgentSees inline hide-self class="p-agent-head__sees">
      <template #lead>
        <PAgentBudget />
        <PAgentOpenWork />
        <PAgentEvidencePanel />
        <PAgentSkillsUsed />
        <span v-if="agent" class="p-agent-head__agent" :title="t('agent.head.agentTitle', { name: agent.display_name, status: statusLabel(agent.status), limits: protocolLimits(agent) })">
          <span class="p-agent-head__dot" :class="tone" />
          <span class="p-agent-head__name">{{ agent.display_name }}</span>
        </span>
      </template>

      <PAgentNavigateSwitch v-if="conversations.active" :conversation-id="conversations.active.id" />
    </PAgentSees>

    <DropdownMenu v-if="conversations.active">
      <DropdownMenuTrigger as-child>
        <button type="button" class="p-agent-head__more" :aria-label="t('agent.conversation.actions')" :title="t('agent.conversation.actions')">
          <PIcon name="more" :size="15" />
        </button>
      </DropdownMenuTrigger>

      <PObjectMenu variant="dropdown" :items="conversationMenu(conversations.active, true)" :label="conversations.active.title" @pick="run" />
    </DropdownMenu>
  </header>
</template>
