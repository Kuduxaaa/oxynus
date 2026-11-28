<script setup lang="ts">
/**
 * Create or edit a token in the docked composer. After creating (or a
 * rotation started from the list) the same panel shows the issued token
 * once; the parent clears `issued` when the panel closes, so the
 * plaintext lives only while it is on screen.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import type { TokenIssued, TokenRead } from '@/api/connectionsTypes'
import { useTokenForm } from '@/composables/useTokenForm'
import { useConnectionsStore } from '@/stores/connections'
import { useVaultsStore } from '@/stores/vaults'
import PConnTokenForm from './PConnTokenForm.vue'
import PConnTokenResult from './PConnTokenResult.vue'
import './connections.css'

interface Props {
  open:    boolean
  token:   TokenRead | null
  issued:  TokenIssued | null
  rotated: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean]; 'update:issued': [value: TokenIssued | null] }>()

const connections = useConnectionsStore()
const vaults = useVaultsStore()
const form = useTokenForm()

const saving = ref<boolean>(false)
const error = ref<string | null>(null)

const title = computed<string>(() => (props.issued ? 'Token issued' : props.token ? `Edit ${props.token.name}` : 'New MCP token'))

const description = computed<string>(() => {
  if (props.issued) {
    return 'Shown once. Copy it into your client now.'
  }

  return props.token ? 'Changes apply to the next request of every agent using this token.' : 'A local personal access token for an MCP client. Not OAuth.'
})

watch(() => props.open, (open) => {
  if (open && !props.issued) {
    form.reset(connections.model, props.token, vaults.activeId)
    error.value = null
  }
}, { immediate: true })

/**
 * The panel can open before the permission model has loaded (straight
 * from the Overview's call to action): start a new token from the
 * default preset once it arrives, instead of an empty Custom matrix.
 */
watch(() => connections.model, (model, previous) => {
  if (model && !previous && props.open && !props.issued && !props.token) {
    form.reset(model, null, vaults.activeId)
  }
})

/**
 * Create or save the token.
 */
async function submit(): Promise<void> {
  if (form.problem.value || saving.value) {
    return
  }

  saving.value = true
  error.value = null

  try {
    if (props.token) {
      const body = form.payload()

      await connections.update(props.token.id, form.keepExpiry.value ? { ...body, expires_at: undefined } : body)
      emit('update:open', false)
    } else {
      emit('update:issued', await connections.create(form.payload()))
    }
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : 'Could not save the token'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <PComposer
    :open="open"
    :title="title"
    :description="description"
    icon="lock"
    size="lg"
    @update:open="(value) => emit('update:open', value)"
  >
    <PConnTokenResult v-if="issued" :issued="issued" :rotated="rotated" />

    <template v-else-if="connections.model">
      <PConnTokenForm :form="form" :model="connections.model" />
      <p v-if="error" class="p-conn-error" role="alert">{{ error }}</p>
    </template>

    <template #footer="{ close }">
      <template v-if="issued">
        <PButton variant="primary" size="md" @click="close">I have copied it</PButton>
      </template>

      <template v-else>
        <span v-if="form.problem.value" class="p-token-composer__problem">{{ form.problem.value }}</span>
        <PButton variant="ghost" size="md" @click="close">Cancel</PButton>
        <PButton variant="accent" size="md" :disabled="!!form.problem.value || saving" @click="submit">
          {{ saving ? 'Saving…' : token ? 'Save changes' : 'Create token' }}
        </PButton>
      </template>
    </template>
  </PComposer>
</template>

<style scoped>
.p-token-composer__problem {
  margin-right: auto;
  font-size: 12px;
  color: var(--fg-faint);
}
</style>
