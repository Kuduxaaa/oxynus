<script setup lang="ts">
/**
 * The footer of the AI composer: what still blocks saving, Back while
 * adding, Cancel, and the step's primary action (Add, Create token,
 * Save, or Done once a token was shown).
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { AiSheet } from '@/composables/useAiComposer'
import type { BridgeFlow } from '@/composables/useBridgeFlow'
import type { ProviderFlow } from '@/composables/useProviderFlow'
import './ai.css'

interface Props {
  sheet:    AiSheet | null
  kind:     'choose' | 'standard' | 'bridge'
  standard: ProviderFlow
  bridge:   BridgeFlow
}

const props = defineProps<Props>()

const emit = defineEmits<{ back: []; close: []; submit: [] }>()

const adding = computed<boolean>(() => props.sheet?.mode === 'add')

const ready = computed<boolean>(() => (props.kind === 'standard' ? props.standard.form.draft.value !== null : props.kind === 'bridge' && (props.bridge.client.value !== null || props.bridge.form.original.value !== null)))

const problem = computed<string | null>(() => {
  if (!ready.value) {
    return null
  }

  return props.kind === 'standard' ? props.standard.form.problem.value : props.bridge.form.problem.value
})

const saving = computed<boolean>(() => props.standard.saving.value || props.bridge.saving.value)

const action = computed<string>(() => {
  if (saving.value) {
    return 'Saving…'
  }

  if (!adding.value) {
    return 'Save changes'
  }

  return props.kind === 'standard' ? 'Add provider' : 'Create token'
})
</script>

<template>
  <template v-if="sheet?.mode === 'issued'">
    <PButton variant="primary" size="md" @click="emit('close')">Done, I copied it</PButton>
  </template>

  <template v-else>
    <span v-if="problem" class="p-ai-footer__problem">{{ problem }}</span>
    <PButton v-if="adding && kind !== 'choose'" variant="ghost" size="md" @click="emit('back')">Back</PButton>
    <PButton variant="ghost" size="md" @click="emit('close')">Cancel</PButton>
    <PButton v-if="ready" variant="accent" size="md" :disabled="!!problem || saving" @click="emit('submit')">{{ action }}</PButton>
  </template>
</template>
