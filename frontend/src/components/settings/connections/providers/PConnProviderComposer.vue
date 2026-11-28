<script setup lang="ts">
/**
 * Add or edit a provider in the docked composer. A new provider starts
 * with its preset (cloud or local), then the connection, credential,
 * model, limits and permissions; saving creates it with read-only
 * grants, then applies the grants chosen here. Editing saves settings,
 * a newly typed credential and the grants in one go. The typed
 * credential lives in this form only until it is sent.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import type { Provider, ProviderPreset } from '@/api/providerTypes'
import { useProviderForm } from '@/composables/useProviderForm'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { sameGrants } from '@/utils/connections/grants'
import PConnProviderForm from './PConnProviderForm.vue'
import PConnProviderGrants from './PConnProviderGrants.vue'
import PConnProviderLimits from './PConnProviderLimits.vue'
import PConnProviderPresets from './PConnProviderPresets.vue'
import '../connections.css'

interface Props {
  open:     boolean
  provider: Provider | null
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean]; saved: [provider: Provider] }>()

const providers = useProvidersStore()
const connections = useConnectionsStore()
const form = useProviderForm()

const saving = ref<boolean>(false)
const error = ref<string | null>(null)

const title = computed<string>(() => (props.provider ? `Edit ${props.provider.display_name}` : form.preset.value ? `Add ${form.preset.value.label}` : 'Add a provider'))
const description = computed<string>(() => (form.preset.value?.mode === 'local' || form.draft.value?.mode === 'local' ? 'Runs on this machine or your network: reached only at the host and port you allow.' : 'Phantom calls the provider itself; nothing is sent until you start a conversation and confirm what it shares.'))

watch(() => props.open, (open) => {
  error.value = null

  if (open && props.provider && providers.catalog) {
    form.edit(props.provider, providers.catalog.presets)
  } else if (open) {
    form.clear()
  }
}, { immediate: true })

/**
 * Start from a preset with read-only grants.
 */
function pick(preset: ProviderPreset): void {
  const readOnly = connections.model?.presets.find((item) => item.key === connections.model?.default_preset)

  form.start(preset, { ...(readOnly?.grants ?? {}) })
}

/**
 * Save settings, then the credential and the grants when they changed.
 */
async function submit(): Promise<void> {
  if (form.problem.value || saving.value) {
    return
  }

  saving.value = true
  error.value = null

  try {
    let saved = props.provider
      ? await providers.update(props.provider.id, form.settings())
      : await providers.create(form.createPayload())

    const secret = form.draft.value!.secret.trim()

    if (props.provider && secret) {
      saved = await providers.setSecret(saved.id, secret)
    }

    if (!sameGrants(saved.grants, form.grants.value) || [...saved.auto_approve].sort().join() !== [...form.autoApprove.value].sort().join()) {
      saved = await providers.setGrants(saved.id, { grants: form.grants.value, auto_approve: form.autoApprove.value })
    }

    form.draft.value!.secret = ''
    emit('saved', saved)
    emit('update:open', false)
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : 'Could not save the provider'
  } finally {
    saving.value = false
  }
}

/**
 * Remove the stored credential.
 */
async function clearSecret(): Promise<void> {
  if (props.provider) {
    form.edit(await providers.clearSecret(props.provider.id), providers.catalog?.presets ?? [])
  }
}
</script>

<template>
  <PComposer :open="open" :title="title" :description="description" icon="agent" size="lg" @update:open="(value) => emit('update:open', value)">
    <PConnProviderPresets v-if="!form.draft.value && providers.catalog" :presets="providers.catalog.presets" @pick="pick" />

    <template v-else-if="form.draft.value">
      <PConnProviderForm :form="form" @clear-secret="clearSecret" />
      <PConnProviderLimits :form="form" />
      <PConnProviderGrants v-if="connections.model" :form="form" :model="connections.model" />
      <p v-if="error" class="p-conn-error" role="alert">{{ error }}</p>
    </template>

    <template #footer="{ close }">
      <span v-if="form.draft.value && form.problem.value" class="p-prov-composer__problem">{{ form.problem.value }}</span>
      <PButton v-if="!provider && form.draft.value" variant="ghost" size="md" @click="form.clear()">Back</PButton>
      <PButton variant="ghost" size="md" @click="close">Cancel</PButton>
      <PButton v-if="form.draft.value" variant="accent" size="md" :disabled="!!form.problem.value || saving" @click="submit">
        {{ saving ? 'Saving…' : provider ? 'Save changes' : 'Add provider' }}
      </PButton>
    </template>
  </PComposer>
</template>

<style scoped>
.p-prov-composer__problem {
  margin-right: auto;
  font-size: 12px;
  color: var(--fg-faint);
}
</style>
