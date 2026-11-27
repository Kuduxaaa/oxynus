<script setup lang="ts">
/**
 * Import panel, docked on the right: paste text or pick a file, choose
 * how it is split and cleaned, check the live preview, then append to or
 * replace the collection.
 */

import { computed, toRef } from 'vue'
import PComposer from '@/components/organisms/PComposer.vue'
import PButton from '@/components/atoms/PButton.vue'
import PImportOptions from './PImportOptions.vue'
import PImportPreview from './PImportPreview.vue'
import PImportSource from './PImportSource.vue'
import type { PayloadCollection } from '@/api/payloadTypes'
import { usePayloadImport } from '@/composables/usePayloadImport'

interface Props {
  collection: PayloadCollection
}

const props = defineProps<Props>()

const open = defineModel<boolean>('open', { required: true })

const state = usePayloadImport(toRef(() => props.collection.id))

const action = computed<string>(() => {
  const count = state.preview.value?.count ?? 0

  if (state.mode.value === 'replace') {
    return `Replace with ${count.toLocaleString()}`
  }

  return count ? `Add ${count.toLocaleString()}` : 'Import'
})

async function submit(): Promise<void> {
  if (await state.run()) {
    open.value = false
  }
}
</script>

<template>
  <PComposer
    v-model:open="open"
    :title="`Import into ${collection.name}`"
    description="Values are kept exactly as read unless you choose to clean them. Nothing is saved until you import."
  >
    <PImportSource :state="state" />
    <PImportOptions :state="state" :existing="collection.item_count" />
    <PImportPreview :state="state" />

    <template #footer="{ close }">
      <PButton variant="ghost" @click="close">Cancel</PButton>
      <PButton
        variant="accent"
        :disabled="!state.request.value || !state.preview.value?.count || !state.preview.value?.fits || state.importing.value"
        @click="submit"
      >
        {{ action }}
      </PButton>
    </template>
  </PComposer>
</template>
