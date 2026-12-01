<script setup lang="ts">
/**
 * Change appearance of a vault (its rail menu): colour and photo, or the
 * picture of the program linked to it. Each change is saved at once, so
 * the vault column follows while the dialog is open.
 */

import { computed, ref } from 'vue'
import PComposer from './PComposer.vue'
import PButton from '../atoms/PButton.vue'
import PVaultAppearance from '../molecules/PVaultAppearance.vue'
import { vaultsApi } from '@/api/resources'
import { toVault } from '@/api/adapters'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { avatarUrl } from '@/utils/vaultAvatar'

const props = defineProps<{ open: boolean; vaultId: number }>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const ui = useUiStore()
const vaults = useVaultsStore()

const busy = ref<boolean>(false)

const vault = computed(() => vaults.items.find((item) => item.id === props.vaultId))

async function apply(call: () => Promise<Parameters<typeof toVault>[0]>): Promise<void> {
  busy.value = true

  try {
    vaults.upsert(toVault(await call()))
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

function setColor(color: string | null): void {
  void apply(() => vaultsApi.update(props.vaultId, { avatar_color: color ?? '' }))
}

function setPicture(picture: string | null): void {
  void apply(() => (picture ? vaultsApi.setAvatar(props.vaultId, picture) : vaultsApi.removeAvatar(props.vaultId)))
}

function fromProgram(): void {
  void apply(() => vaultsApi.avatarFromProgram(props.vaultId))
}
</script>

<template>
  <PComposer
    :open="open"
    title="Change appearance"
    :description="vault ? `How ${vault.name} shows in the vault column.` : ''"
    icon="vault"
    @update:open="(value: boolean) => emit('update:open', value)"
  >
    <PVaultAppearance
      v-if="vault"
      :name="vault.name"
      :color="vault.avatar_color"
      :picture="avatarUrl(vault)"
      :program="Boolean(vault.program_url)"
      @update:color="setColor"
      @update:picture="setPicture"
      @program="fromProgram"
    />

    <template #footer>
      <PButton variant="accent" :disabled="busy" @click="emit('update:open', false)">Done</PButton>
    </template>
  </PComposer>
</template>
