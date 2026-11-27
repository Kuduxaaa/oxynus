<script setup lang="ts">
/**
 * Payload library sidebar: search, inline creation of a collection (in
 * this vault or the global library), and the collections grouped by
 * owner with their item counts. Archived collections appear on request.
 */

import { computed, nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import type { PayloadCollection } from '@/api/payloadTypes'
import { usePayloadActions } from '@/composables/usePayloadActions'
import { usePayloadsStore } from '@/stores/payloads'

const store = usePayloadsStore()
const actions = usePayloadActions()

const search = ref<string>('')
const creating = ref<boolean>(false)
const name = ref<string>('')
const global = ref<boolean>(false)
const input = ref<HTMLInputElement | null>(null)

function matches(collection: PayloadCollection): boolean {
  const query = search.value.trim().toLowerCase()

  if (!query) {
    return true
  }

  return [collection.name, collection.category ?? '', ...collection.tags].some((value) => value.toLowerCase().includes(query))
}

const groups = computed(() => [
  { label: 'This vault', items: store.own.filter(matches) },
  { label: 'Global', items: store.global.filter(matches) },
])

const footer = computed<string>(() => {
  const count = store.collections.length

  return `${count} ${count === 1 ? 'collection' : 'collections'}`
})

async function startCreate(): Promise<void> {
  creating.value = true
  await nextTick()
  input.value?.focus()
}

function cancel(): void {
  creating.value = false
  name.value = ''
}

async function create(): Promise<void> {
  const value = name.value.trim()

  if (!value) {
    return cancel()
  }

  const created = await actions.create({ name: value }, global.value)

  if (created) {
    cancel()
    await store.open(created.id)
  }
}
</script>

<template>
  <PSecondaryNav title="Payloads" :footer="footer">
    <template #action>
      <button type="button" class="p-payside__add" aria-label="New collection" title="New collection" @click="startCreate">
        <PIcon name="plus" :size="14" />
      </button>
    </template>

    <div class="p-payside">
      <label class="p-payside__search">
        <PIcon name="search" :size="13" />
        <input v-model="search" type="search" placeholder="Filter collections" aria-label="Filter collections" />
      </label>

      <form v-if="creating" class="p-payside__create" @submit.prevent="create" @keydown.esc="cancel">
        <input ref="input" v-model="name" type="text" placeholder="Collection name" aria-label="Collection name" maxlength="120" />
        <div class="p-payside__create-row">
          <button type="button" class="p-payside__scope" :class="{ 'is-on': !global }" @click="global = false">This vault</button>
          <button type="button" class="p-payside__scope" :class="{ 'is-on': global }" @click="global = true">Global</button>
          <span class="p-payside__spacer" />
          <button type="submit" class="p-payside__create-go" :disabled="!name.trim()">Create</button>
        </div>
      </form>

      <div v-if="!store.loaded && store.loading" class="p-payside__loading">
        <span v-for="index in 4" :key="index" class="phantom-skeleton" />
      </div>

      <p v-else-if="store.error" class="p-payside__error">{{ store.error }}</p>

      <template v-else>
        <section v-for="group in groups" :key="group.label" class="p-payside__group">
          <h3>{{ group.label }}</h3>

          <PNavRow
            v-for="collection in group.items"
            :key="collection.id"
            :label="collection.name"
            :sub="collection.category ?? undefined"
            :active="store.activeId === collection.id"
            :class="{ 'is-archived': collection.archived }"
            @click="store.open(collection.id)"
          >
            <template #trailing>
              <span class="p-payside__count">{{ collection.item_count.toLocaleString() }}</span>
            </template>
          </PNavRow>

          <p v-if="!group.items.length" class="p-payside__empty">{{ search ? 'No match' : 'None yet' }}</p>
        </section>
      </template>

      <label class="p-payside__archived">
        <input v-model="store.showArchived" type="checkbox" />
        Show archived
      </label>
    </div>
  </PSecondaryNav>
</template>

<style scoped>
.p-payside {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding-bottom: 12px;
}

.p-payside__add {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  color: var(--fg-faint);
  transition: color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease);
}

.p-payside__add:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-payside__search {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-faint);
}

.p-payside__search input,
.p-payside__create input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 12.5px;
  color: var(--fg);
}

.p-payside__create {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  animation: p-payside-in var(--dur) var(--ease-out);
}

.p-payside__create input {
  height: 28px;
  font-size: 13px;
}

.p-payside__create-row {
  display: flex;
  align-items: center;
  gap: 4px;
}

.p-payside__spacer {
  flex: 1;
}

.p-payside__scope {
  height: 24px;
  padding: 0 8px;
  border-radius: 6px;
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-payside__scope.is-on {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-payside__create-go {
  height: 26px;
  padding: 0 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--bg);
  background: var(--fg);
}

.p-payside__create-go:disabled {
  opacity: 0.35;
}

.p-payside__group {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-payside__group h3 {
  margin: 0 0 4px;
  padding: 0 8px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-payside__count {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}

.p-payside__empty,
.p-payside__error {
  margin: 0;
  padding: 4px 8px;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-payside__error {
  color: var(--err);
}

.is-archived {
  opacity: 0.55;
}

.p-payside__loading {
  display: grid;
  gap: 6px;
}

.p-payside__loading span {
  height: 30px;
  border-radius: var(--r-2);
}

.p-payside__archived {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 8px;
  font-size: 12px;
  color: var(--fg-faint);
  cursor: pointer;
}

.p-payside__archived input {
  accent-color: var(--accent);
}

@keyframes p-payside-in {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }
}
</style>
