<script setup lang="ts">
/**
 * Standard AI, after the provider was picked (and when editing one):
 * where it is and its key, the model (listed by the provider as soon as
 * the address and key are valid), limits and budgets, and what the
 * model may do in Phantom.
 */

import { useConnectionsStore } from '@/stores/connections'
import type { ProviderFlow } from '@/composables/useProviderFlow'
import PConnProviderForm from '../connections/providers/PConnProviderForm.vue'
import PConnProviderGrants from '../connections/providers/PConnProviderGrants.vue'
import PConnProviderLimits from '../connections/providers/PConnProviderLimits.vue'
import '../connections/connections.css'

interface Props {
  flow: ProviderFlow
}

defineProps<Props>()

const connections = useConnectionsStore()
</script>

<template>
  <PConnProviderForm :form="flow.form" @clear-secret="flow.clearSecret" />
  <PConnProviderLimits :form="flow.form" />
  <PConnProviderGrants v-if="connections.model" :form="flow.form" :model="connections.model" />
  <p v-if="flow.error.value" class="p-conn-error" role="alert">{{ flow.error.value }}</p>
</template>
