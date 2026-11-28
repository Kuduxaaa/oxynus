<script setup lang="ts">
/**
 * The model of a provider conversation, next to the agent picker: the
 * provider's default until another is chosen, from the models the
 * provider lists (discovered when the menu opens). A new conversation
 * keeps the choice as a draft; an existing one saves it at once and the
 * next turn uses it.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { AgentRead } from '@/api/connectionsTypes'
import { t } from '@/i18n'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { modeLabel } from '@/stores/agentRoster'
import { useProvidersStore } from '@/stores/providers'

interface Props {
  agent: AgentRead
}

const props = defineProps<Props>()

const conversations = useAgentConversationsStore()
const providers = useProvidersStore()

const loading = ref<boolean>(false)
const failed = ref<string | null>(null)

const providerId = computed<number>(() => props.agent.provider!.id)
const current = computed<string | null>(() => conversations.active?.model ?? conversations.draftModel ?? props.agent.provider?.model ?? null)
const models = computed(() => providers.models[providerId.value] ?? [])

/**
 * Discover the models when the menu opens.
 */
async function opened(open: boolean): Promise<void> {
  if (!open || models.value.length) {
    return
  }

  loading.value = true
  failed.value = null

  try {
    await providers.discover(providerId.value)
  } catch (error) {
    failed.value = error instanceof Error ? error.message : t('agent.model.couldNotList')
  } finally {
    loading.value = false
  }
}

/**
 * Use a model for this conversation.
 */
function choose(model: string): void {
  if (conversations.active) {
    void conversations.update(conversations.active.id, { model })
  } else {
    conversations.draftModel = model
  }
}
</script>

<template>
  <DropdownMenu @update:open="opened">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-model" :aria-label="t('agent.model.aria', { name: current ?? t('agent.model.notChosen') })">
        <span class="p-model__name">{{ current ?? t('agent.model.choose') }}</span>
        <PIcon name="more" :size="12" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="start" side="top" :side-offset="6" class="w-72">
      <DropdownMenuLabel class="p-model__label">{{ t('agent.model.label', { name: agent.display_name, mode: modeLabel(agent.provider?.mode === 'local' ? 'local' : 'remote') }) }}</DropdownMenuLabel>
      <DropdownMenuItem v-if="loading" disabled>{{ t('agent.model.listing') }}</DropdownMenuItem>
      <DropdownMenuItem v-else-if="failed" disabled>{{ failed }}</DropdownMenuItem>
      <DropdownMenuItem v-for="model in models" :key="model.id" class="p-model__item" @select="choose(model.id)">
        <span class="p-model__id">{{ model.id }}</span>
        <PIcon v-if="model.id === current" name="check" :size="13" />
      </DropdownMenuItem>
      <DropdownMenuItem v-if="!loading && !failed && !models.length" disabled>{{ t('agent.model.none') }}</DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-model {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  max-width: 200px;
  padding: 0 8px;
  border-radius: 7px;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-model:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-model__name,
.p-model__id {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-model__label {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-model__item {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 12px;
}
</style>
