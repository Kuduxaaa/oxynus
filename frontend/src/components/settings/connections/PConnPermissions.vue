<script setup lang="ts">
/**
 * Permissions: choose a token, edit its grants with a preset and the
 * resource × action matrix, save. Below, the hard rules no grant can
 * override, as the backend lists them.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import type { Grants } from '@/api/connectionsTypes'
import { useConnectionsStore } from '@/stores/connections'
import { useUiStore } from '@/stores/ui'
import { normalize, sameGrants } from '@/utils/connections/grants'
import PConnGrantMatrix from './PConnGrantMatrix.vue'
import PConnPresetPick from './PConnPresetPick.vue'
import './connections.css'

const connections = useConnectionsStore()
const ui = useUiStore()

const live = computed(() => connections.tokens.filter((token) => token.status !== 'revoked'))
const selectedId = ref<string>('')
const draft = ref<Grants>({})
const saving = ref<boolean>(false)

const selected = computed(() => live.value.find((token) => String(token.id) === selectedId.value) ?? null)
const changed = computed<boolean>(() => selected.value !== null && !sameGrants(selected.value.grants, draft.value))
const options = computed(() => live.value.map((token) => ({ value: String(token.id), label: `${token.name} · ${token.prefix}` })))

watch(live, (tokens) => {
  if (!tokens.some((token) => String(token.id) === selectedId.value)) {
    selectedId.value = tokens[0] ? String(tokens[0].id) : ''
  }
}, { immediate: true })

watch(selected, (token) => {
  draft.value = token ? normalize(token.grants) : {}
}, { immediate: true })

/**
 * Save the draft grants on the token.
 */
async function save(): Promise<void> {
  if (!selected.value) {
    return
  }

  saving.value = true

  try {
    await connections.update(selected.value.id, { grants: normalize(draft.value) })
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>Permissions</h2>
        <p>Grants are checked by the backend before every MCP tool and resource. Changes apply to the token's next request and close its open streams.</p>
      </div>
    </header>

    <div v-if="!live.length" class="p-conn-empty">
      <strong>No active tokens</strong>
      <span>Grants belong to tokens. Create a token first; Read only is its default.</span>
    </div>

    <template v-else-if="connections.model">
      <div class="p-permissions__bar">
        <label class="p-conn-field"><span>Token</span><PSelect v-model="selectedId" :options="options" size="md" /></label>
        <span v-if="changed" class="p-permissions__dirty">Unsaved changes</span>
        <PButton variant="ghost" size="md" :disabled="!changed || saving" @click="draft = normalize(selected?.grants ?? {})">Reset</PButton>
        <PButton variant="accent" size="md" :disabled="!changed || saving" @click="save">{{ saving ? 'Saving…' : 'Save grants' }}</PButton>
      </div>

      <PConnPresetPick v-model="draft" :presets="connections.model.presets" :disabled="saving" />
      <PConnGrantMatrix v-model="draft" :applicable="connections.model.applicable" :disabled="saving" />
    </template>

    <section v-if="connections.model" class="p-conn-card" aria-labelledby="hard-rules">
      <h3 id="hard-rules" class="p-permissions__rules-title">Never granted to agents</h3>
      <p class="p-permissions__rules-text">These stay refused in the backend for every token and in development mode, whatever the matrix says.</p>
      <ul class="p-permissions__rules">
        <li v-for="rule in connections.model.hard_rules" :key="rule">{{ rule }}</li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.p-permissions__bar {
  display: flex;
  align-items: center;
  gap: 10px;
}

.p-permissions__bar > :first-child {
  flex: 1;
  max-width: 420px;
}

.p-permissions__dirty {
  margin-left: auto;
  font-size: 12px;
  color: var(--warn);
}

.p-permissions__rules-title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
}

.p-permissions__rules-text {
  margin: 0;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-permissions__rules {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12.5px;
  color: var(--fg-muted);
}
</style>
