<script setup lang="ts">
/**
 * What the model may do in Phantom: the provider agent's grants (a
 * preset or the matrix, read only by default) and, for each granted
 * action beyond reading, whether it may run without asking. Everything
 * else waits for your approval in the conversation; destructive tools
 * always ask, and the hard rules stay refused whatever is granted.
 */

import { computed } from 'vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { PermissionModel } from '@/api/connectionsTypes'
import type { ProviderForm } from '@/composables/useProviderForm'
import { RESOURCE_LABELS, type ResourceKey } from '@/utils/connections/grants'
import PConnGrantMatrix from '../PConnGrantMatrix.vue'
import PConnPresetPick from '../PConnPresetPick.vue'
import '../connections.css'
import './providers.css'

interface Props {
  form:  ProviderForm
  model: PermissionModel
}

const props = defineProps<Props>()

const applicable = computed(() => {
  const { bridge: _bridge, ...rest } = props.model.applicable

  return rest
})

/**
 * Words for one `resource.action`.
 */
function label(key: string): string {
  const [resource, action] = key.split('.') as [ResourceKey, string]

  return `${action} ${RESOURCE_LABELS[resource]?.label.toLowerCase() ?? resource}`
}

/**
 * Allow or stop allowing one grant without asking.
 */
function flip(key: string, on: boolean): void {
  const current = props.form.autoApprove.value.filter((item) => item !== key)

  props.form.autoApprove.value = on ? [...current, key].sort() : current
}
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Permissions</h3>
      <p class="p-composer-section__hint">The functions the model can call are Phantom's own capabilities, limited to these grants and to the conversation's vault. Read only is the default.</p>
    </header>

    <PConnPresetPick v-model="form.grants.value" :presets="model.presets" />
    <PConnGrantMatrix v-model="form.grants.value" :applicable="applicable" />
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Allowed without asking</h3>
      <p class="p-composer-section__hint">Reading never asks. Anything else waits for Approve or Deny in the conversation unless you switch it on here. Destructive tools always ask.</p>
    </header>

    <div v-if="form.choices.value.length" class="p-prov-switches" role="group" aria-label="Allowed without asking">
      <label v-for="key in form.choices.value" :key="key" class="p-prov-switch">
        <span><code>{{ key }}</code> · {{ label(key) }}</span>
        <PToggle :model-value="form.autoApprove.value.includes(key)" :aria-label="`Allow ${key} without asking`" @update:model-value="(value: boolean) => flip(key, value)" />
      </label>
    </div>

    <p v-else class="p-conn-meta">Nothing beyond reading is granted, so nothing can run without asking.</p>
  </section>
</template>
