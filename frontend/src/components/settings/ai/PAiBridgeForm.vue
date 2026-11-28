<script setup lang="ts">
/**
 * Bridge, step two (and editing a Bridge connection): its name, what it
 * may do (a preset, Read only to Full access, or the matrix) and when
 * its token expires. The token reaches every vault; one limited to some
 * vaults before that can be made global here.
 */

import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { PermissionModel } from '@/api/connectionsTypes'
import type { TokenForm } from '@/composables/useTokenForm'
import { EXPIRY_OPTIONS, describeExpiry } from '@/utils/connections/expiry'
import PConnGrantMatrix from '../connections/PConnGrantMatrix.vue'
import PConnPresetPick from '../connections/PConnPresetPick.vue'
import './ai.css'

interface Props {
  form:         TokenForm
  model:        PermissionModel
  placeholder?: string
}

withDefaults(defineProps<Props>(), { placeholder: 'My agent' })
</script>

<template>
  <section class="p-composer-section">
    <div class="p-composer-row p-composer-row--wide-first">
      <PFormField label="Name" required hint="Shown in the Agent picker and the activity.">
        <PInput v-model="form.name.value" :placeholder="placeholder" autofocus />
      </PFormField>

      <PFormField label="Note" hint="Optional; where and why it is used.">
        <PInput v-model="form.description.value" placeholder="Recon assistant" />
      </PFormField>
    </div>

    <p v-if="form.restricted.value" class="p-ai-note">
      This token is limited to {{ form.original.value!.vault_ids.length }} {{ form.original.value!.vault_ids.length === 1 ? 'vault' : 'vaults' }}, set before AI access became global.
      <label class="p-conn-field"><PToggle v-model="form.makeGlobal.value" aria-label="Allow every vault" /> Allow every vault</label>
    </p>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Permissions</h3>
      <p class="p-composer-section__hint">Checked by Phantom before every tool call. Full access is everything a grant can allow; the rules on the Access tab stay refused whatever you pick.</p>
    </header>

    <PConnPresetPick v-model="form.grants.value" :presets="model.presets" />
    <PConnGrantMatrix v-model="form.grants.value" :applicable="model.applicable" />
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Expiry</h3>
      <p v-if="form.original.value" class="p-composer-section__hint">{{ describeExpiry(form.original.value.expires_at) }}.</p>
    </header>

    <label v-if="form.original.value" class="p-conn-field">
      <PToggle :model-value="!form.keepExpiry.value" aria-label="Change expiry" @update:model-value="(value: boolean) => (form.keepExpiry.value = !value)" />
      Change expiry
    </label>

    <div v-if="!form.keepExpiry.value" class="p-ai-expiry">
      <PSegmented v-model="form.expiry.value" :options="EXPIRY_OPTIONS" label="Expires after" />
      <input v-if="form.expiry.value === 'custom'" v-model="form.customDate.value" type="date" class="p-ai-date" aria-label="Expiry date" />
    </div>
  </section>
</template>
