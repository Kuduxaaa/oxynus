<script setup lang="ts">
/**
 * Activity: what agents did (the audit trail of every tool call,
 * refusal and token change) and what models cost (tokens the providers
 * reported, with estimates kept apart).
 */

import { ref } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PConnActivity from '../connections/PConnActivity.vue'
import PConnProviderUsage from '../connections/providers/PConnProviderUsage.vue'
import { useProvidersStore } from '@/stores/providers'
import './ai.css'

const providers = useProvidersStore()

const view = ref<'calls' | 'usage'>('calls')

const VIEWS = [
  { value: 'calls' as const, label: 'Agent calls' },
  { value: 'usage' as const, label: 'Model usage' },
]
</script>

<template>
  <div class="p-ai-section">
    <PSegmented v-model="view" class="p-ai-views" :options="VIEWS" label="Activity" />

    <PConnActivity v-if="view === 'calls'" />
    <PConnProviderUsage v-else-if="providers.items.length" />
    <p v-else class="p-conn-empty">Usage appears once a model provider has answered on the Agent page.</p>
  </div>
</template>
