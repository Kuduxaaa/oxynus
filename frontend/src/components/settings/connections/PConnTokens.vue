<script setup lang="ts">
/**
 * MCP tokens: the list, and the composer to create, edit or show an
 * issued token. The plaintext of a created or rotated token is held in
 * this component only while the composer shows it.
 */

import { ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { TokenIssued, TokenRead } from '@/api/connectionsTypes'
import { useConnectionsStore } from '@/stores/connections'
import { useUiStore } from '@/stores/ui'
import PConnTokenComposer from './PConnTokenComposer.vue'
import PConnTokenRow from './PConnTokenRow.vue'
import './connections.css'

const props = defineProps<{ create?: boolean }>()

const emit = defineEmits<{ created: [] }>()

const connections = useConnectionsStore()
const ui = useUiStore()

const open = ref<boolean>(false)
const editing = ref<TokenRead | null>(null)
const issued = ref<TokenIssued | null>(null)
const rotated = ref<boolean>(false)
const busy = ref<number | null>(null)

/**
 * Open the composer for a new token, or to edit one.
 */
function compose(token: TokenRead | null = null): void {
  editing.value = token
  issued.value = null
  rotated.value = false
  open.value = true
}

/**
 * Rotate and show the new secret once.
 */
async function rotate(token: TokenRead): Promise<void> {
  busy.value = token.id

  try {
    issued.value = await connections.rotate(token.id)
    rotated.value = true
    editing.value = null
    open.value = true
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = null
  }
}

/**
 * Revoke a token.
 */
async function revoke(token: TokenRead): Promise<void> {
  busy.value = token.id

  try {
    await connections.revoke(token.id)
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = null
  }
}

watch(open, (value) => {
  if (!value) {
    issued.value = null
    editing.value = null
  }
})

watch(() => props.create, (value) => {
  if (value) {
    compose()
    emit('created')
  }
}, { immediate: true })
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>MCP tokens</h2>
        <p>Every MCP request needs one of these as <code class="p-conn-mono">Authorization: Bearer</code>. Each token carries its own vaults and grants; the full token is shown only once.</p>
      </div>

      <PButton variant="accent" size="md" @click="compose()">
        <template #icon><PIcon name="plus" :size="14" /></template>
        New token
      </PButton>
    </header>

    <div v-if="connections.tokens.length" class="p-conn-list" aria-label="Tokens">
      <PConnTokenRow
        v-for="token in connections.tokens"
        :key="token.id"
        :token="token"
        :presets="connections.model?.presets ?? []"
        :busy="busy === token.id"
        @edit="compose(token)"
        @rotate="rotate(token)"
        @revoke="revoke(token)"
      />
    </div>

    <div v-else class="p-conn-empty">
      <strong>No tokens yet</strong>
      <span>MCP clients get <code class="p-conn-mono">401</code> until they send a token. Create one, then paste the configuration it shows into Claude Code, Codex or another MCP client.</span>
      <PButton variant="secondary" size="sm" @click="compose()">Create the first token</PButton>
    </div>

    <PConnTokenComposer v-model:open="open" v-model:issued="issued" :token="editing" :rotated="rotated" />
  </div>
</template>
