<script setup lang="ts">
/**
 * What the agent sees of this window, in one line ("Sees: History ·
 * request #812 · 3 selected · filter host=…"), from the published
 * workspace context, with the switch that pauses sharing for the open
 * conversation (agents read the context only through a conversation
 * that shares it).
 */

import { computed } from 'vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useWorkspaceContextStore } from '@/stores/workspaceContext'
import { contextPieces } from '@/utils/agent/contextSummary'

const context = useWorkspaceContextStore()
const conversations = useAgentConversationsStore()

const sharing = computed<boolean>(() => conversations.active?.share_context ?? true)
const pieces = computed<string[]>(() => contextPieces(context.context))
const line = computed<string>(() => pieces.value.join(' · '))

function setSharing(value: boolean): void {
  if (conversations.active) {
    void conversations.update(conversations.active.id, { share_context: value })
  }
}
</script>

<template>
  <div class="p-sees" :class="{ 'is-paused': !sharing }">
    <span class="p-sees__label">{{ sharing ? 'Sees' : 'Paused' }}</span>
    <span class="p-sees__line" :title="sharing ? line : 'The agent cannot read this window while sharing is paused'">
      <template v-if="sharing">{{ line }}</template>
      <template v-else>Nothing from this window</template>
    </span>
    <span v-if="context.status === 'error'" class="p-sees__error" :title="context.error ?? ''">not updated</span>
    <PToggle
      :model-value="sharing"
      :disabled="!conversations.active"
      :aria-label="sharing ? 'Pause context sharing for this conversation' : 'Share this window with the agent'"
      :title="conversations.active ? '' : 'New conversations share the view; pause it once the conversation exists'"
      @update:model-value="setSharing"
    />
  </div>
</template>

<style scoped>
.p-sees {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 30px;
  padding: 0 12px 0 14px;
  font-size: 11.5px;
  color: var(--fg-subtle);
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-sees__label {
  flex-shrink: 0;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-sees__line {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.p-sees.is-paused .p-sees__label,
.p-sees.is-paused .p-sees__line {
  color: var(--warn);
}

.p-sees__error {
  flex-shrink: 0;
  color: var(--err);
}
</style>
