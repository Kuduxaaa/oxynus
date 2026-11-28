<script setup lang="ts">
/**
 * The model and its limits: the default model (picked from the models
 * the provider lists, or typed), context and output bounds, the request
 * timeout, optional pricing used only for cost estimates, and the token
 * budgets that stop a conversation before it exceeds them.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import type { ProviderForm } from '@/composables/useProviderForm'
import { useProvidersStore } from '@/stores/providers'
import { failureText } from '@/utils/connections/providers'
import '../connections.css'
import './providers.css'

interface Props {
  form: ProviderForm
}

const props = defineProps<Props>()

const providers = useProvidersStore()

const discovering = ref<boolean>(false)
const problem = ref<string | null>(null)

const draft = computed(() => props.form.draft.value!)
const saved = computed(() => props.form.original.value)
const found = computed(() => (saved.value ? providers.models[saved.value.id] ?? [] : []))

const options = computed(() => {
  const list = found.value.map((model) => ({ value: model.id, label: model.label === model.id ? model.id : `${model.label} · ${model.id}` }))

  if (draft.value.model && !list.some((item) => item.value === draft.value.model)) {
    list.unshift({ value: draft.value.model, label: draft.value.model })
  }

  return list
})

/**
 * List the provider's models.
 */
async function discover(): Promise<void> {
  if (!saved.value) {
    return
  }

  discovering.value = true
  problem.value = null

  try {
    const models = await providers.discover(saved.value.id, true)

    if (!draft.value.model && models[0]) {
      draft.value.model = models[0].id
    }
  } catch (failure) {
    const code = (failure as { code?: string }).code ?? null

    problem.value = `${failureText(code)}${failure instanceof Error ? `: ${failure.message}` : ''}`
  } finally {
    discovering.value = false
  }
}
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Model</h3>
      <p class="p-composer-section__hint">{{ saved ? 'Discover lists what the provider offers now.' : 'Type a model id now, or save and discover the list.' }} Each conversation can pick another model.</p>
    </header>

    <PFormField label="Default model">
      <template v-if="saved" #action>
        <PButton variant="ghost" size="sm" :disabled="discovering" @click="discover">{{ discovering ? 'Listing…' : 'Discover models' }}</PButton>
      </template>

      <PSelect v-if="options.length > 1 || found.length" v-model="draft.model" :options="options" />
      <PInput v-else v-model="draft.model" mono placeholder="e.g. llama3.1:8b" />
    </PFormField>

    <p v-if="problem" class="p-conn-error" role="alert">{{ problem }}</p>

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
