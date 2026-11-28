<script setup lang="ts">
/**
 * Activity: what agents did (the audit trail of every tool call,
 * refusal and token change) and what models cost (tokens the providers
 * reported, with estimates kept apart).
 */

import { computed, ref } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PConnActivity from '../connections/PConnActivity.vue'
import PConnProviderUsage from '../connections/providers/PConnProviderUsage.vue'
import { t } from '@/i18n'
import { useProvidersStore } from '@/stores/providers'
import './ai.css'

const providers = useProvidersStore()

const view = ref<'calls' | 'usage'>('calls')

const VIEWS = computed(() => [
  { value: 'calls' as const, label: t('ai.activity.calls') },
  { value: 'usage' as const, label: t('ai.activity.usage') },
])
</script>

<template>
  <div class="p-ai-section">
    <PSegmented v-model="view" class="p-ai-views" :options="VIEWS" :label="t('ai.activity.label')" />

    <PConnActivity v-if="view === 'calls'" />
    <PConnProviderUsage v-else-if="providers.items.length" />
    <p v-else class="p-conn-empty">{{ t('ai.activity.usageEmpty') }}</p>
  </div>
</template>
