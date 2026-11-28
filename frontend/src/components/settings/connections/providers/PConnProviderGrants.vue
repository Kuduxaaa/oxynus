<script setup lang="ts">
/**
 * What the model may do in Phantom: the provider agent's grants (a
 * preset, Read only by default, up to Full access, or the matrix) and,
 * for each granted action beyond reading, whether it may run without
 * asking. Everything else waits for your approval in the conversation;
 * the hard rules stay refused whatever is granted.
 */

import { computed } from 'vue'
import type { PermissionModel } from '@/api/connectionsTypes'
import type { ProviderForm } from '@/composables/useProviderForm'
import PAiAutoApprove from '../../ai/PAiAutoApprove.vue'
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
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Permissions</h3>
      <p class="p-composer-section__hint">The functions the model can call are Phantom's own capabilities, limited to these grants. In a conversation it works in that conversation's vault, and may create new vaults when granted. Read only is the default.</p>
    </header>

    <PConnPresetPick v-model="form.grants.value" :presets="model.presets" />
    <PConnGrantMatrix v-model="form.grants.value" :applicable="applicable" />
  </section>

  <PAiAutoApprove v-model="form.autoApprove.value" :grants="form.grants.value" />
</template>
