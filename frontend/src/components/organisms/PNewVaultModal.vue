<script setup lang="ts">
/**
 * "New vault" modal: creates a vault from name, platform, target domain,
 * and optional program URL and scope rules (`useVaultForm`, fields in
 * `PVaultFormFields`, shared with the onboarding's first vault step).
 *
 * Shows backend errors inline. Two-way bound via `v-model:open`.
 */
import { watch } from 'vue'
import PComposer from './PComposer.vue'
import PButton from '../atoms/PButton.vue'
import PVaultFormFields from '../molecules/PVaultFormFields.vue'
import { useVaultForm } from '@/composables/useVaultForm'
import { useUiStore } from '@/stores/ui'
import { t } from '@/i18n'

interface Props {
  open: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const ui = useUiStore()
const form = useVaultForm()

watch(
  () => props.open,
  (open) => {
    if (open) {
      form.error.value = null
    }
  },
)

function close(): void {
  emit('update:open', false)
}

async function submit(): Promise<void> {
  const vault = await form.submit()

  if (!vault) {
    return
  }

  ui.notify(t('shell.newVault.created', { name: vault.name }))
  form.reset()
  close()
}
</script>

<template>
  <PComposer
    :open="open"
    :title="t('shell.newVault.title')"
    :description="t('shell.newVault.description')"
    icon="vault"
    @update:open="(v: boolean) => emit('update:open', v)"
  >
    <PVaultFormFields :form="form" />

    <template #footer>
      <PButton variant="ghost" @click="close">{{ t('common.actions.cancel') }}</PButton>
      <PButton variant="accent" :disabled="!form.canSubmit.value" @click="submit">
        {{ form.submitting.value ? t('shell.newVault.creating') : t('shell.newVault.create') }}
      </PButton>
    </template>
  </PComposer>
</template>
