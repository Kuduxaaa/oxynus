<script setup lang="ts">
/**
 * Settings → Connections → AI providers: the configured providers with
 * their status and last test, Add provider (cloud presets, OpenAI-
 * compatible endpoints, Ollama and LM Studio on this machine), test,
 * edit, enable, remove, and the usage panel. Provider use is optional:
 * nothing is called until you add one and start a conversation with it.
 */

import { onMounted, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Provider } from '@/api/providerTypes'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { useUiStore } from '@/stores/ui'
import PConnProviderComposer from './PConnProviderComposer.vue'
import PConnProviderRow from './PConnProviderRow.vue'
import PConnProviderUsage from './PConnProviderUsage.vue'
import '../connections.css'

const props = defineProps<{ create?: boolean }>()

const emit = defineEmits<{ created: [] }>()

const providers = useProvidersStore()
const connections = useConnectionsStore()
const ui = useUiStore()

const open = ref<boolean>(false)
const editing = ref<Provider | null>(null)
const busy = ref<number | null>(null)

/**
 * Open the composer for a new provider, or to edit one.
 */
function compose(provider: Provider | null = null): void {
  editing.value = provider
  open.value = true
}

/**
 * Run an action on one provider, reporting failures.
 */
async function act(provider: Provider, run: () => Promise<unknown>): Promise<void> {
  busy.value = provider.id

  try {
    await run()
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = null
  }
}

/**
 * Test and say how it went.
 */
async function test(provider: Provider): Promise<void> {
  await act(provider, async () => {
    const result = await providers.test(provider.id)

    ui.notify(result.ok ? `${provider.display_name}: connected, ${result.model_count} models (${result.latency_ms} ms)` : `${provider.display_name}: ${result.message ?? result.code}`, result.ok ? 'neutral' : 'danger')
  })
}

onMounted(() => void providers.load())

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
        <h2>AI providers</h2>
        <p>Phantom calls the model itself and runs the functions it asks for through the same permissions as any agent. Keys stay in the backend; local models are reached only at the address you allow.</p>
      </div>

      <PButton variant="accent" size="md" @click="compose()">
        <template #icon><PIcon name="plus" :size="14" /></template>
        Add provider
      </PButton>
    </header>

    <p v-if="providers.error" class="p-conn-error" role="alert">
      Could not load providers: {{ providers.error }}
      <PButton variant="ghost" size="sm" @click="providers.load()">Retry</PButton>
    </p>

    <div v-if="!providers.loaded" class="phantom-skeleton p-conn-loading" role="status" aria-busy="true" aria-label="Loading" />

    <div v-else-if="providers.items.length" class="p-conn-list" aria-label="Providers">
      <PConnProviderRow
        v-for="provider in providers.items"
        :key="provider.id"
        :provider="provider"
        :presets="connections.model?.presets ?? []"
        :busy="busy === provider.id"
        @test="test(provider)"
        @edit="compose(provider)"
        @enable="(value) => act(provider, () => providers.update(provider.id, { enabled: value }))"
        @remove="act(provider, () => providers.remove(provider.id))"
      />
    </div>

    <div v-else class="p-conn-empty">
      <strong>No providers yet</strong>
      <span>Add a cloud provider with its API key, or a model on this machine (Ollama, LM Studio). It appears in the Agent picker; before its first message you see exactly what it will receive.</span>
      <PButton variant="secondary" size="sm" @click="compose()">Add the first provider</PButton>
    </div>

    <PConnProviderUsage v-if="providers.loaded && providers.items.length" />

    <PConnProviderComposer v-model:open="open" :provider="editing" @saved="(saved) => saved && providers.refresh(saved.id)" />
  </div>
</template>
