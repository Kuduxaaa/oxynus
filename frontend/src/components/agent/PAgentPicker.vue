<script setup lang="ts">
/**
 * Who the conversation is with. A new conversation picks among the
 * vault's connected agents (status from real activity, protocol limits
 * stated), including the model providers configured in Settings, which
 * Phantom calls itself; an existing one shows its agent.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { t } from '@/i18n'
import { protocolLimits, statusLabel, useAgentRosterStore } from '@/stores/agentRoster'
import PAgentMonogram from './PAgentMonogram.vue'

const roster = useAgentRosterStore()
const conversations = useAgentConversationsStore()

const agent = computed(() => roster.byId(conversations.agentId))
const locked = computed<boolean>(() => conversations.active !== null)
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child :disabled="locked">
      <button type="button" class="p-picker" :class="{ 'is-locked': locked }" :title="agent?.display_name ?? t('agent.picker.none')">
        <span aria-hidden="true" class="p-picker__mark"><PAgentMonogram :name="agent?.display_name ?? '?'" :status="agent?.status ?? 'disconnected'" :size="18" /></span>
        <span class="p-picker__name">{{ agent?.display_name ?? t('agent.picker.none') }}</span>
        <span class="sr-only">, {{ t('agent.picker.choose') }}</span>
        <PIcon v-if="!locked" name="more" :size="12" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="start" side="top" :side-offset="6" class="w-72">
      <DropdownMenuLabel class="p-picker__label">{{ t('agent.picker.talkTo') }}</DropdownMenuLabel>
      <DropdownMenuItem v-for="item in roster.forVault" :key="item.id" class="p-picker__item" @select="conversations.draftAgentId = item.id">
        <PAgentMonogram :name="item.display_name" :status="item.status" :size="20" />
        <span class="p-picker__text">
          <strong>{{ item.display_name }}</strong>
          <span>{{ t('agent.picker.line', { status: statusLabel(item.status), limits: protocolLimits(item) }) }}</span>
        </span>
        <PIcon v-if="item.id === conversations.agentId" name="check" :size="13" />
      </DropdownMenuItem>
      <DropdownMenuItem v-if="!roster.forVault.length" disabled>{{ t('agent.picker.noneForVault') }}</DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-picker__mark {
  display: inline-flex;
}

.p-picker {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 28px;
  max-width: 220px;
  padding: 0 8px 0 5px;
  border-radius: 7px;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-picker:hover:not(.is-locked) {
  background: var(--hover);
  color: var(--fg);
}

.p-picker.is-locked {
  cursor: default;
}

.p-picker__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-picker__label {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-picker__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.p-picker__text strong {
  font-size: 13px;
  color: var(--fg);
}

.p-picker__text span {
  font-size: 11.5px;
  color: var(--fg-faint);
}
</style>
