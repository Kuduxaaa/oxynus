<script setup lang="ts">
/**
 * Access: what each connection may do, in one place. Pick a model
 * provider or a Bridge connection on the left; on the right its preset,
 * the resource × action matrix and, for a provider, what runs without
 * asking. Below, the rules no grant can override, as the backend lists
 * them. Access is global: every connection works across all vaults.
 */

import { computed, ref, watch } from 'vue'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { connectionRows } from '@/utils/connections/unified'
import PAiAccessEditor from './PAiAccessEditor.vue'
import PAiRules from './PAiRules.vue'
import './ai.css'

const connections = useConnectionsStore()
const providers = useProvidersStore()

const rows = computed(() => connectionRows(providers.items, connections.tokens, connections.agents, connections.model?.presets ?? []).filter((row) => !row.token || row.token.status === 'active'))
const selected = ref<string>('')
const current = computed(() => rows.value.find((row) => row.key === selected.value) ?? null)

watch(rows, (list) => {
  if (!list.some((row) => row.key === selected.value)) {
    selected.value = list[0]?.key ?? ''
  }
}, { immediate: true })

/**
 * Move the selection with the arrow keys.
 */
function move(step: number): void {
  const index = rows.value.findIndex((row) => row.key === selected.value)
  const next = rows.value[(index + step + rows.value.length) % rows.value.length]

  if (next) {
    selected.value = next.key
    document.getElementById(`p-ai-access-${next.key}`)?.focus()
  }
}
</script>

<template>
  <div class="p-ai-section">
    <div v-if="rows.length" class="p-ai-access">
      <div class="p-ai-access__list" role="listbox" aria-label="Connection" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)">
        <button
          v-for="row in rows"
          :id="`p-ai-access-${row.key}`"
          :key="row.key"
          type="button"
          role="option"
          class="p-ai-access__item"
          :class="{ 'is-on': row.key === selected }"
          :aria-selected="row.key === selected"
          :tabindex="row.key === selected ? 0 : -1"
          @click="selected = row.key"
        >
          <strong>{{ row.name }}</strong>
          <span><span class="p-ai-kind-badge" :data-kind="row.kind">{{ row.kind === 'standard' ? 'Standard AI' : 'Bridge' }}</span> {{ row.access }}</span>
        </button>
      </div>

      <PAiAccessEditor v-if="current && connections.model" :key="current.key" :row="current" :model="connections.model" />
    </div>

    <p v-else class="p-conn-empty">Add a connection first; its permissions are set here and when you add it.</p>

    <PAiRules />
  </div>
</template>
