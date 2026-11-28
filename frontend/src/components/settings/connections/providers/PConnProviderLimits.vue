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
import { t } from '@/i18n'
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
    list.unshift({ value: draft.value.model, label: t('connections.providers.limits.notListed', { model: draft.value.model }) })
  }

  return list
})

const picking = computed<boolean>(() => discovery.models.value.length > 0 && !manual.value)

const hint = computed<string>(() => {
  if (discovery.state.value === 'waiting') {
    return props.form.draft.value?.mode === 'local' ? t('connections.providers.limits.waitingLocal') : t('connections.providers.limits.waitingRemote')
  }

  return discovery.state.value === 'listing' ? t('connections.providers.limits.listing') : discovery.message.value
})
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ t('connections.providers.limits.model') }}</h3>
      <p class="p-composer-section__hint">{{ t('connections.providers.limits.modelHint') }}</p>
    </header>

    <PFormField :label="t('connections.providers.limits.defaultModel')">
      <template #action>
        <PButton v-if="discovery.models.value.length" variant="ghost" size="sm" @click="manual = !manual">{{ manual ? t('connections.providers.limits.pickFromList') : t('connections.providers.limits.typeInstead') }}</PButton>
        <PButton v-if="discovery.state.value !== 'waiting'" variant="ghost" size="sm" :disabled="discovery.state.value === 'listing'" @click="discovery.run()">{{ t('connections.providers.limits.refresh') }}</PButton>
      </template>

      <PSelect v-if="picking" v-model="draft.model" :options="options" />
      <PInput v-else v-model="draft.model" mono :placeholder="t('connections.providers.limits.modelPlaceholder')" />
    </PFormField>

    <p class="p-prov-discovery" :class="`is-${discovery.state.value}`" role="status" aria-live="polite">{{ hint }}</p>

    <div class="p-prov-grid p-prov-grid--3">
      <PFormField :label="t('connections.providers.limits.contextLimit')" :hint="t('connections.providers.limits.contextHint')">
        <PInput v-model="draft.contextLimit" type="number" mono placeholder="—" />
      </PFormField>

      <PFormField :label="t('connections.providers.limits.maxOutput')" :hint="t('connections.providers.limits.maxOutputHint')">
        <PInput v-model="draft.maxOutput" type="number" mono />
      </PFormField>

      <PFormField :label="t('connections.providers.limits.timeout')" :hint="t('connections.providers.limits.timeoutHint')">
        <PInput v-model="draft.timeout" type="number" mono />
      </PFormField>
    </div>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ t('connections.providers.limits.pricing') }}</h3>
      <p class="p-composer-section__hint">{{ t('connections.providers.limits.pricingHint') }}</p>
    </header>

    <div class="p-prov-grid">
      <PFormField :label="t('connections.providers.limits.priceIn')">
        <PInput v-model="draft.priceIn" type="number" mono :placeholder="t('connections.providers.limits.notPriced')" />
      </PFormField>

      <PFormField :label="t('connections.providers.limits.priceOut')">
        <PInput v-model="draft.priceOut" type="number" mono :placeholder="t('connections.providers.limits.notPriced')" />
      </PFormField>

      <PFormField :label="t('connections.providers.limits.perConversation')">
        <PInput v-model="draft.budgetConversation" type="number" mono :placeholder="t('connections.providers.limits.noBudget')" />
      </PFormField>

      <PFormField :label="t('connections.providers.limits.perDay')">
        <PInput v-model="draft.budgetDaily" type="number" mono :placeholder="t('connections.providers.limits.noBudget')" />
      </PFormField>
    </div>
  </section>
</template>
