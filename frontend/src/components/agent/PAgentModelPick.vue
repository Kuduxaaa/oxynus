<script setup lang="ts">
/**
 * The model of a provider conversation, next to the agent picker: the
 * provider's default until another is chosen, from the models the
 * provider lists (discovered once when the picker appears, so the button
 * can show the model's name, and listed again on request). Each model shows the provider's name for it, its id and its
 * context window; a search field filters them, and the arrow keys move
 * from the field into the list. A new conversation keeps the choice as
 * a draft; an existing one saves it at once and the next turn uses it.
 */

import { computed, nextTick, onMounted, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import type { AgentRead } from '@/api/connectionsTypes'
import { useArrowNavigation } from '@/composables/useArrowNavigation'
import { t } from '@/i18n'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { modeLabel } from '@/stores/agentRoster'
import { useProvidersStore } from '@/stores/providers'
import { contextSize, filterModels, modelName } from '@/utils/agent/models'

interface Props {
  agent: AgentRead
}

const props = defineProps<Props>()

const conversations = useAgentConversationsStore()
const providers = useProvidersStore()

const open = ref<boolean>(false)
const loading = ref<boolean>(false)
const failed = ref<string | null>(null)
const query = ref<string>('')
const list = ref<HTMLElement | null>(null)
const search = ref<HTMLInputElement | null>(null)

const providerId = computed<number>(() => props.agent.provider!.id)
const current = computed<string | null>(() => conversations.active?.model ?? conversations.draftModel ?? props.agent.provider?.model ?? null)
const models = computed(() => providers.models[providerId.value] ?? [])
const shown = computed(() => filterModels(models.value, query.value))
const currentName = computed<string | null>(() => modelName(models.value.find((model) => model.id === current.value), current.value))

useArrowNavigation(list, 'button.p-model__item')

onMounted(() => {
  if (!models.value.length) {
    void providers.discover(providerId.value).catch(() => undefined)
  }
})

/**
 * List the provider's models (cached unless `force`).
 */
async function discover(force = false): Promise<void> {
  loading.value = true
  failed.value = null

  try {
    await providers.discover(providerId.value, force)
  } catch (error) {
    failed.value = error instanceof Error ? error.message : t('agent.model.couldNotList')
  } finally {
    loading.value = false
  }
}

async function toggled(value: boolean): Promise<void> {
  open.value = value
  query.value = ''

  if (!value) {
    return
  }

  if (!models.value.length) {
    await discover()
  }

  await nextTick()
  search.value?.focus()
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

  open.value = false
}

/**
 * Arrow down from the field moves into the list; Enter takes the first
 * match.
 */
function fromSearch(event: KeyboardEvent): void {
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    list.value?.querySelector<HTMLElement>('button.p-model__item')?.focus()
  } else if (event.key === 'Enter' && shown.value[0]) {
    event.preventDefault()
    choose(shown.value[0].id)
  }
}
</script>

<template>
  <Popover :open="open" @update:open="toggled">
    <PopoverTrigger as-child>
      <button type="button" class="p-model" :class="{ 'is-open': open }" :aria-label="t('agent.model.aria', { name: currentName ?? t('agent.model.notChosen') })" :title="current ?? undefined">
        <span class="p-model__spark" aria-hidden="true" />
        <span class="p-model__name">{{ currentName ?? t('agent.model.choose') }}</span>
        <PIcon name="chevron-down" :size="12" class="p-model__caret" />
      </button>
    </PopoverTrigger>

    <PopoverContent align="end" side="top" :side-offset="8" class="p-model__pop">
      <header class="p-model__head">
        <span class="p-model__provider">{{ t('agent.model.label', { name: agent.display_name, mode: modeLabel(agent.provider?.mode === 'local' ? 'local' : 'remote') }) }}</span>
        <button type="button" class="p-model__refresh" :title="t('agent.model.refresh')" :aria-label="t('agent.model.refresh')" :disabled="loading" @click="discover(true)">
          <PIcon name="refresh" :size="13" :class="{ 'is-spinning': loading }" />
        </button>
      </header>

      <label class="p-model__search">
        <PIcon name="search" :size="13" />
        <input ref="search" v-model="query" type="text" :placeholder="t('agent.model.search')" :aria-label="t('agent.model.search')" spellcheck="false" @keydown="fromSearch">
      </label>

      <div ref="list" class="p-model__list" role="listbox" :aria-label="t('agent.model.search')">
        <p v-if="loading && !models.length" class="p-model__note">{{ t('agent.model.listing') }}</p>
        <p v-else-if="failed" class="p-model__note is-error">{{ failed }}</p>
        <p v-else-if="!models.length" class="p-model__note">{{ t('agent.model.none') }}</p>
        <p v-else-if="!shown.length" class="p-model__note">{{ t('agent.model.noMatch') }}</p>

        <button
          v-for="model in shown"
          :key="model.id"
          type="button"
          role="option"
          class="p-model__item"
          :class="{ 'is-current': model.id === current }"
          :aria-selected="model.id === current"
          @click="choose(model.id)"
        >
          <span class="p-model__text">
            <span class="p-model__title">{{ modelName(model) }}</span>
            <span class="p-model__meta">
              <span v-if="modelName(model) !== model.id" class="p-model__id">{{ model.id }}</span>
              <span v-if="contextSize(model.context_limit)" class="p-model__ctx">{{ t('agent.model.context', { size: contextSize(model.context_limit) ?? '' }) }}</span>
            </span>
          </span>
          <PIcon v-if="model.id === current" name="check" :size="14" class="p-model__check" />
        </button>
      </div>
    </PopoverContent>
  </Popover>
</template>

<style scoped>
.p-model {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 28px;
  max-width: 220px;
  padding: 0 8px 0 9px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-model:hover,
.p-model.is-open {
  background: var(--hover);
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-model:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.p-model__spark {
  flex: none;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
}

.p-model__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-model__caret {
  flex: none;
  color: var(--fg-faint);
  transition: transform var(--dur-fast) var(--ease);
}

.p-model.is-open .p-model__caret {
  transform: rotate(180deg);
}

:global(.p-model__pop) {
  width: 320px;
  padding: 6px;
}

.p-model__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 4px 4px 6px 6px;
}

.p-model__provider {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-model__refresh {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: var(--r-1);
  color: var(--fg-faint);
}

.p-model__refresh:hover:not(:disabled) {
  background: var(--hover);
  color: var(--fg);
}

.is-spinning {
  animation: p-model-spin 0.9s linear infinite;
}

@keyframes p-model-spin {
  to {
    transform: rotate(360deg);
  }
}

.p-model__search {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  margin: 0 2px 6px;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  color: var(--fg-faint);
}

.p-model__search:focus-within {
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-model__search input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  font-size: 12.5px;
  color: var(--fg);
  outline: none;
}

.p-model__list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  max-height: min(320px, 50vh);
  overflow-y: auto;
}

.p-model__note {
  margin: 0;
  padding: 10px 8px;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-model__note.is-error {
  color: var(--err);
}

.p-model__item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 7px 8px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-model__item:hover,
.p-model__item:focus-visible {
  background: var(--hover);
  outline: none;
}

.p-model__item.is-current {
  background: var(--selected);
}

.p-model__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}

.p-model__title {
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  color: var(--fg);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-model__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-model__id {
  overflow: hidden;
  font-family: var(--font-sans);
  font-variant-numeric: tabular-nums;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-model__ctx {
  flex: none;
}

.p-model__check {
  flex: none;
  color: var(--accent-text);
}

@media (prefers-reduced-motion: reduce) {
  .is-spinning {
    animation: none;
  }
}
</style>
