<script setup lang="ts">
/**
 * One vault in the vault column: its initials on a tile, a pill on the
 * column edge when it is the active vault (a short one on hover), a dot
 * in its platform's colour, and a pulse while a scan runs in it. Click
 * switches to it; right click (or Shift+F10) opens its menu
 * (`vaultRailMenu`).
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useVaultsStore } from '@/stores/vaults'
import type { Vault } from '@/types'
import { vaultRailMenu, type VaultRailAction } from '@/utils/menus/vault'

interface Props {
  vault:  Vault
  active: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ select: [id: number] }>()

const router = useRouter()
const vaults = useVaultsStore()
const menu = useObjectMenu()

const items = computed(() => vaultRailMenu(props.vault, props.active))

const initials = computed<string>(() => {
  const parts = props.vault.name.split(/[\s._-]+/).filter(Boolean)
  const letters = parts.length > 1 ? parts.slice(0, 2).map((part) => part[0]) : [...(parts[0] ?? '?')].slice(0, 2)

  return letters.join('').toUpperCase()
})

const running = computed<boolean>(() => (props.vault.stats?.scans_running ?? 0) > 0)

function run(action: VaultRailAction): void {
  const vault = props.vault

  switch (action) {
    case 'open':     emit('select', vault.id); break
    case 'overview': vaults.setActive(vault.id); void router.push('/'); break
    case 'domain':   void menu.copy(vault.target_domain, 'Domain copied'); break
    case 'program':  window.open(vault.program_url ?? '', '_blank', 'noopener,noreferrer'); break
    case 'attach':   menu.attach('vault', vault.id, vault.name); break
    case 'manage':   vaults.setActive(vault.id); void router.push('/'); break
  }
}
</script>

<template>
  <div class="p-vault-avatar" :class="{ 'is-active': active }">
    <span class="p-vault-avatar__pill" aria-hidden="true" />

    <ContextMenu :modal="false">
      <ContextMenuTrigger class="p-vault-avatar__trigger">
        <Tooltip>
          <TooltipTrigger as-child>
            <button
              type="button"
              class="p-vault-avatar__tile"
              :aria-label="`${initials}, ${vault.name}`"
              :aria-current="active ? 'true' : undefined"
              @click="emit('select', vault.id)"
            >
              <span class="p-vault-avatar__initials">{{ initials }}</span>
              <span class="p-vault-avatar__platform" :style="{ background: `var(--glyph-${vault.platform.toLowerCase()}, var(--fg-faint))` }" />
              <span v-if="running" class="p-vault-avatar__running" />
            </button>
          </TooltipTrigger>

          <TooltipContent side="right" :side-offset="12">
            <span class="p-vault-avatar__tip">
              <strong>{{ vault.name }}</strong>
              <span>{{ vault.target_domain }}</span>
            </span>
          </TooltipContent>
        </Tooltip>
      </ContextMenuTrigger>

      <PObjectMenu :items="items" :label="vault.name" @pick="run" />
    </ContextMenu>
  </div>
</template>

<style scoped>
.p-vault-avatar {
  position: relative;
  width: 100%;
  display: flex;
  justify-content: center;
}

.p-vault-avatar__pill {
  position: absolute;
  left: 0;
  top: 50%;
  width: 4px;
  height: 0;
  border-radius: 0 4px 4px 0;
  background: var(--fg);
  transform: translateY(-50%);
  transition: height var(--dur) var(--ease-out);
}

.p-vault-avatar:hover .p-vault-avatar__pill {
  height: 18px;
}

.p-vault-avatar.is-active .p-vault-avatar__pill {
  height: 36px;
}

.p-vault-avatar__tile {
  position: relative;
  width: 44px;
  height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 22px;
  background: var(--surface-2);
  color: var(--fg-muted);
  transition:
    border-radius var(--dur) var(--ease-out),
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-vault-avatar__trigger {
  display: inline-flex;
}

.p-vault-avatar__tile:hover,
.p-vault-avatar__trigger[data-state='open'] .p-vault-avatar__tile {
  border-radius: var(--r-4);
  background: var(--surface-3);
  color: var(--fg);
}

.p-vault-avatar.is-active .p-vault-avatar__tile {
  border-radius: var(--r-4);
  background: var(--accent-soft);
  color: var(--fg);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 35%, transparent);
}

.p-vault-avatar__tile:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px var(--focus);
}

.p-vault-avatar__initials {
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.p-vault-avatar__platform {
  position: absolute;
  right: -1px;
  bottom: -1px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  box-shadow: 0 0 0 3px var(--bg-sunken);
}

.p-vault-avatar__running {
  position: absolute;
  top: -1px;
  right: -1px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--bg-sunken);
  animation: p-vault-avatar-pulse 1.6s var(--ease-in-out) infinite;
}

.p-vault-avatar__tip {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-vault-avatar__tip span {
  color: var(--fg-faint);
  font-size: 11.5px;
}

@keyframes p-vault-avatar-pulse {
  50% {
    opacity: 0.35;
  }
}
</style>
