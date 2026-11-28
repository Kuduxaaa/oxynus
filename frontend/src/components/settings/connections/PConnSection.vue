<script setup lang="ts">
/**
 * One Connections section with the shared loading and error states: the
 * connection data is loaded once from the backend, then each section
 * renders from the store.
 */

import { onMounted } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { SettingsSection } from '@/utils/settingsSections'
import { useConnectionsStore } from '@/stores/connections'
import PConnActivity from './PConnActivity.vue'
import PConnAgents from './PConnAgents.vue'
import PConnLater from './PConnLater.vue'
import PConnOverview from './PConnOverview.vue'
import PConnPermissions from './PConnPermissions.vue'
import PConnTokens from './PConnTokens.vue'
import './connections.css'

interface Props {
  section: SettingsSection
  create:  boolean
}

defineProps<Props>()

const emit = defineEmits<{ go: [section: SettingsSection, create?: boolean]; created: [] }>()

const connections = useConnectionsStore()

onMounted(() => {
  void connections.load()
})
</script>

<template>
  <PConnLater
    v-if="section === 'providers'"
    title="AI providers"
    text="Phantom will call model providers itself (OpenAI, Anthropic, DeepSeek, Gemini, OpenAI-compatible endpoints, Ollama, LM Studio), with keys kept in a backend secret store and never exposed over MCP."
  />

  <PConnLater
    v-else-if="section === 'remote'"
    title="Remote access"
    text="A versioned Bridge API for agents running elsewhere, off by default and reached only through a secure channel you set up. Remote MCP will use standard OAuth, not these local tokens."
  />

  <p v-else-if="connections.error && !connections.loaded" class="p-conn-error" role="alert">
    Could not load connections: {{ connections.error }}
    <PButton variant="ghost" size="sm" @click="connections.load()">Retry</PButton>
  </p>

  <div v-else-if="!connections.loaded" class="phantom-skeleton p-conn-loading" role="status" aria-busy="true" aria-label="Loading" />

  <PConnOverview v-else-if="section === 'overview'" @go="(next, create) => emit('go', next as SettingsSection, create)" />
  <PConnAgents v-else-if="section === 'agents'" />
  <PConnTokens v-else-if="section === 'tokens'" :create="create" @created="emit('created')" />
  <PConnPermissions v-else-if="section === 'permissions'" />
  <PConnActivity v-else-if="section === 'activity'" />
</template>
