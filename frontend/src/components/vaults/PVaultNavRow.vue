<script setup lang="ts">
/**
 * One vault in the Vaults list: platform glyph, name, program domain and
 * a pulse while a scan runs. Click makes it the active vault; right
 * click (or Shift+F10) opens its menu (`vaultMenu`): switch to it,
 * rename in place (F2), copy the domain, open the program page, attach
 * it, and delete it, asked in the row (Delete asks too).
 */

import { computed, nextTick, ref } from 'vue'
import PRunningPulse from '@/components/atoms/PRunningPulse.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PPlatformGlyph from '@/components/molecules/PPlatformGlyph.vue'
import PRowConfirm from '@/components/molecules/PRowConfirm.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useVaultsStore } from '@/stores/vaults'
import type { Vault } from '@/types'
import { vaultMenu, type VaultAction } from '@/utils/menus/vault'

interface Props {
  vault:  Vault
  active: boolean
}

const props = defineProps<Props>()

const vaults = useVaultsStore()
const menu = useObjectMenu()

const step = ref<'rename' | 'delete' | null>(null)
const draft = ref<string>('')
const busy = ref<boolean>(false)
const field = ref<HTMLInputElement | null>(null)
const root = ref<HTMLElement | null>(null)

const items = computed(() => vaultMenu(props.vault, props.active))

function refocus(): void {
  void nextTick(() => root.value?.querySelector<HTMLElement>('.p-nav-row')?.focus())
}

async function start(next: 'rename' | 'delete'): Promise<void> {
  step.value = next

  if (next === 'rename') {
    draft.value = props.vault.name
    await nextTick()
    field.value?.select()
  }
}

async function rename(save: boolean): Promise<void> {
  if (step.value !== 'rename') {
    return
  }

  const name = draft.value.trim()

  step.value = null

  if (save && name && name !== props.vault.name) {
    try {
      await vaults.update(props.vault.id, { name })
      menu.ui.notify(`Renamed to ${name}`)
    } catch (error) {
      menu.ui.fail(error)
    }
  }

  refocus()
}

async function remove(): Promise<void> {
  const name = props.vault.name

  busy.value = true

  try {
    await vaults.remove(props.vault.id)
    menu.ui.notify(`Vault ${name} deleted`)
  } catch (error) {
    menu.ui.fail(error)
    step.value = null
    refocus()
  } finally {
    busy.value = false
  }
}

function run(action: VaultAction): void {
  const vault = props.vault

  switch (action) {
    case 'open':    vaults.setActive(vault.id); break
    case 'rename':  void start('rename'); break
    case 'domain':  void menu.copy(vault.target_domain, 'Domain copied'); break
    case 'program': window.open(vault.program_url, '_blank', 'noopener,noreferrer'); break
    case 'attach':  menu.attach('vault', vault.id, vault.name); break
    case 'delete':  void start('delete'); break
  }
}

function onKey(event: KeyboardEvent): void {
  if (event.key === 'F2') {
    event.preventDefault()
    void start('rename')
  } else if (event.key === 'Delete') {
    event.preventDefault()
    void start('delete')
  }
}

function keep(): void {
  step.value = null
  refocus()
}
</script>

<template>
  <div ref="root">
    <input
      v-if="step === 'rename'"
      ref="field"
      v-model="draft"
      class="p-vault-nav__rename"
      maxlength="120"
      aria-label="Vault name"
      @keydown.enter.prevent="rename(true)"
      @keydown.esc.stop.prevent="rename(false)"
      @blur="rename(true)"
    />

    <PRowConfirm
      v-else-if="step === 'delete'"
      :message="`Delete ${vault.name}? Deletes every target, scan, finding, capture and payload in it.`"
      action="Delete vault"
      :busy="busy"
      @keep="keep"
      @confirm="remove"
    />

    <ContextMenu v-else :modal="false">
      <ContextMenuTrigger as-child>
        <PNavRow :active="active" :label="vault.name" :sub="vault.target_domain" @click="vaults.setActive(vault.id)" @keydown="onKey">
          <template #leading>
            <PPlatformGlyph :platform="vault.platform" />
          </template>

          <template v-if="vault.stats.scans_running > 0" #trailing>
            <PRunningPulse />
          </template>
        </PNavRow>
      </ContextMenuTrigger>

      <PObjectMenu :items="items" :label="vault.name" @pick="run" />
    </ContextMenu>
  </div>
</template>

<style scoped>
.p-vault-nav__rename {
  width: 100%;
  height: 34px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 13px;
  color: var(--fg);
}
</style>
