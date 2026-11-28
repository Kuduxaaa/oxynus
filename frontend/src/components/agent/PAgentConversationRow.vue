<script setup lang="ts">
/**
 * One conversation in the Agent sidebar: title, agent and last activity;
 * right-click to rename in place, pin, archive or restore, and pause or
 * resume context sharing.
 */

import { computed, nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuSeparator, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { Conversation } from '@/api/bridgeTypes'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useAgentRosterStore } from '@/stores/agentRoster'
import { relative } from '@/utils/connections/expiry'
import PAgentMonogram from './PAgentMonogram.vue'

interface Props {
  conversation: Conversation
}

const props = defineProps<Props>()

const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()

const editing = ref<boolean>(false)
const name = ref<string>('')
const field = ref<HTMLInputElement | null>(null)

const agent = computed(() => roster.byId(props.conversation.agent_id))
const sub = computed<string>(() => [agent.value?.display_name ?? 'Agent removed', props.conversation.last_message_at ? relative(props.conversation.last_message_at) : 'no messages'].join(' · '))

async function rename(): Promise<void> {
  name.value = props.conversation.title
  editing.value = true

  await nextTick()
  field.value?.select()
}

function commit(): void {
  const next = name.value.trim()

  editing.value = false

  if (next && next !== props.conversation.title) {
    void conversations.update(props.conversation.id, { title: next })
  }
}
</script>

<template>
  <input
    v-if="editing"
    ref="field"
    v-model="name"
    class="p-conv-rename"
    aria-label="Conversation title"
    maxlength="200"
    @keydown.enter.prevent="commit"
    @keydown.esc.prevent="editing = false"
    @blur="commit"
  />

  <ContextMenu v-else :modal="false">
    <ContextMenuTrigger as-child>
      <PNavRow :label="conversation.title" :sub="sub" :active="conversations.activeId === conversation.id" @click="conversations.select(conversation.id)">
        <template #leading>
          <PAgentMonogram :name="agent?.display_name ?? '?'" :status="agent?.status ?? null" :size="20" />
        </template>
        <template v-if="conversation.pinned || !conversation.share_context" #trailing>
          <PIcon v-if="!conversation.share_context" name="lock" :size="11" title="Context sharing paused" />
          <PIcon v-if="conversation.pinned" name="star" :size="11" />
        </template>
      </PNavRow>
    </ContextMenuTrigger>

    <ContextMenuContent class="w-56">
      <ContextMenuItem @select="rename"><PIcon name="note" :size="14" />Rename</ContextMenuItem>
      <ContextMenuItem @select="conversations.update(conversation.id, { pinned: !conversation.pinned })">
        <PIcon name="star" :size="14" />{{ conversation.pinned ? 'Unpin' : 'Pin' }}
      </ContextMenuItem>
      <ContextMenuItem @select="conversations.update(conversation.id, { share_context: !conversation.share_context })">
        <PIcon :name="conversation.share_context ? 'lock' : 'eye'" :size="14" />{{ conversation.share_context ? 'Pause context sharing' : 'Share this view again' }}
      </ContextMenuItem>
      <ContextMenuSeparator class="bg-hair" />
      <ContextMenuItem @select="conversations.update(conversation.id, { archived: !conversation.archived_at })">
        <PIcon name="archive" :size="14" />{{ conversation.archived_at ? 'Restore' : 'Archive' }}
      </ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped>
.p-conv-rename {
  width: 100%;
  height: 34px;
  padding: 0 8px;
  border-radius: var(--r-2);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 13px;
  color: var(--fg);
  outline: none;
}
</style>
