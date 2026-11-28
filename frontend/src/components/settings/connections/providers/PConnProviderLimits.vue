<script setup lang="ts">
/**
 * The model and its limits: the default model (listed by the provider
 * as soon as its address and key are valid and preselected, or typed by
 * hand), context and output bounds, the request timeout, optional
 * pricing used only for cost estimates, and the token budgets that stop
 * a conversation before it exceeds them.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import type { ProviderForm } from '@/composables/useProviderForm'
import { useModelDiscovery } from '@/composables/useModelDiscovery'
import '../connections.css'
import './providers.css'
import '../../ai/ai.css'

interface Props {
  form: ProviderForm
}

const props = defineProps<Props>()

const discovery = useModelDiscovery(props.form)

const manual = ref<boolean>(false)

const draft = computed(() => props.form.draft.value!)

const options = computed(() => {
  const list = discovery.models.value.map((model) => ({ value: model.id, label: model.label === model.id ? model.id : `${model.label} · ${model.id}` }))

  if (draft.value.model && !list.some((item) => item.value === draft.value.model)) {
    list.unshift({ value: draft.value.model, label: `${draft.value.model} (not listed)` })
  }

  return list
})

const picking = computed<boolean>(() => discovery.models.value.length > 0 && !manual.value)

const hint = computed<string>(() => {
  if (discovery.state.value === 'waiting') {
    return props.form.draft.value?.mode === 'local' ? 'Allow the host and port above and the models are listed here.' : 'Enter the base URL and key above and the models are listed here.'
  }

  return discovery.state.value === 'listing' ? 'Asking the provider for its models…' : discovery.message.value
})
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Model</h3>
      <p class="p-composer-section__hint">The default for new conversations; each conversation can pick another.</p>
    </header>

    <PFormField label="Default model">
      <template #action>
        <PButton v-if="discovery.models.value.length" variant="ghost" size="sm" @click="manual = !manual">{{ manual ? 'Pick from the list' : 'Type it instead' }}</PButton>
        <PButton v-if="discovery.state.value !== 'waiting'" variant="ghost" size="sm" :disabled="discovery.state.value === 'listing'" @click="discovery.run()">Refresh</PButton>
      </template>

      <PSelect v-if="picking" v-model="draft.model" :options="options" />
      <PInput v-else v-model="draft.model" mono placeholder="e.g. gpt-4o-mini, llama3.1:8b" />
    </PFormField>

    <p class="p-prov-discovery" :class="`is-${discovery.state.value}`" role="status" aria-live="polite">{{ hint }}</p>

    <div class="p-prov-grid p-prov-grid--3">
      <PFormField label="Context limit" hint="Tokens; blank for the model's.">
        <PInput v-model="draft.contextLimit" type="number" mono placeholder="—" />
      </PFormField>

      <PFormField label="Max output" hint="Tokens per answer.">
        <PInput v-model="draft.maxOutput" type="number" mono />
      </PFormField>

      <PFormField label="Timeout" hint="Seconds.">
        <PInput v-model="draft.timeout" type="number" mono />
      </PFormField>
    </div>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Pricing and budgets</h3>
      <p class="p-composer-section__hint">Pricing only estimates costs; usage always shows the tokens the provider reported. A budget stops a conversation before a call could exceed it.</p>
    </header>

    <div class="p-prov-grid">
      <PFormField label="Input, $ per million tokens">
        <PInput v-model="draft.priceIn" type="number" mono placeholder="Not priced" />
      </PFormField>

      <PFormField label="Output, $ per million tokens">
        <PInput v-model="draft.priceOut" type="number" mono placeholder="Not priced" />
      </PFormField>

      <PFormField label="Tokens per conversation">
        <PInput v-model="draft.budgetConversation" type="number" mono placeholder="No budget" />
      </PFormField>

      <PFormField label="Tokens per day">
        <PInput v-model="draft.budgetDaily" type="number" mono placeholder="No budget" />
      </PFormField>
    </div>
  </section>
</template>
