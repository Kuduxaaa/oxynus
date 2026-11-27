<script setup lang="ts">
/**
 * Header of an open collection: the name (renamed in place), who owns it,
 * counts and dates, and the collection actions. Category, tags and
 * description are edited below it in `PPayloadDetails`.
 */

import { computed, ref, watch } from 'vue'
import PPayloadActions from './PPayloadActions.vue'
import type { PayloadCollection } from '@/api/payloadTypes'
import { usePayloadActions } from '@/composables/usePayloadActions'
import { formatSize } from '@/utils/payloads'

interface Props {
  collection: PayloadCollection
}

const props = defineProps<Props>()

const emit = defineEmits<{ import: [] }>()

const actions = usePayloadActions()

const name = ref<string>(props.collection.name)

watch(() => props.collection.name, (value) => {
  name.value = value
})

const updated = computed<string>(() => {
  const value = props.collection.updated_at ?? props.collection.created_at

  return new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
})

async function rename(): Promise<void> {
  const value = name.value.trim()

  if (!value || value === props.collection.name) {
    name.value = props.collection.name

    return
  }

  if (!(await actions.update(props.collection.id, { name: value }))) {
    name.value = props.collection.name
  }
}
</script>

<template>
  <header class="p-payhead">
    <div class="p-payhead__main">
      <div class="p-payhead__title">
        <h1 class="sr-only">{{ collection.name }}</h1>
        <input
          v-model="name"
          class="p-payhead__name"
          aria-label="Collection name"
          spellcheck="false"
          maxlength="120"
          :disabled="collection.archived"
          @keydown.enter="($event.target as HTMLInputElement).blur()"
          @keydown.esc="name = collection.name; ($event.target as HTMLInputElement).blur()"
          @blur="rename"
        />
        <span class="p-payhead__badge" :class="`is-${collection.scope}`">{{ collection.scope === 'global' ? 'Global' : 'This vault' }}</span>
        <span v-if="collection.archived" class="p-payhead__badge is-archived">Archived</span>
      </div>

      <p class="p-payhead__meta">
        <span><b>{{ collection.item_count.toLocaleString() }}</b> {{ collection.item_count === 1 ? 'item' : 'items' }}</span>
        <span>{{ formatSize(collection.total_bytes) }}</span>
        <span>Updated {{ updated }}</span>
        <span v-if="collection.actor === 'agent'">Created by an agent</span>
        <span v-if="collection.origin === 'duplicate'">Copy</span>
      </p>
    </div>

    <PPayloadActions :collection="collection" @import="emit('import')" />
  </header>
</template>

<style scoped>
.p-payhead {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.p-payhead__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.p-payhead__title {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.p-payhead__name {
  min-width: 0;
  max-width: 100%;
  field-sizing: content;
  margin-left: -6px;
  padding: 2px 6px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  background: transparent;
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
  transition: background-color var(--dur-fast) var(--ease), box-shadow var(--dur-fast) var(--ease);
}

.p-payhead__name:hover:not(:disabled) {
  background: var(--hover);
}

.p-payhead__name:focus {
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-payhead__badge {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-muted);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-payhead__badge.is-global {
  color: var(--accent);
  background: var(--accent-soft);
  box-shadow: none;
}

.p-payhead__badge.is-archived {
  color: var(--fg-faint);
}

.p-payhead__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-payhead__meta b {
  font-family: var(--font-mono);
  font-weight: 500;
  color: var(--fg-muted);
}
</style>
