<script setup lang="ts">
/**
 * One vault in the vault column: its picture, or its initials on its
 * colour, a pill on the column edge when it is the active vault (a short
 * one on hover), and a pulsing dot while a scan runs in it (the tooltip
 * says so, with the vault's domain and platform). Click switches to it;
 * right click (or Shift+F10) opens its menu (`vaultRailMenu`), which
 * also changes its appearance.
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { avatarUrl, initials as lettersOf } from '@/utils/vaultAvatar'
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

const ui = useUiStore()

const initials = computed<string>(() => lettersOf(props.vault.name))
const picture = computed<string | null>(() => avatarUrl(props.vault))
const PLATFORMS: Record<string, string> = { HACKERONE: 'HackerOne', BUGCROWD: 'Bugcrowd', INTIGRITI: 'Intigriti', YESWEHACK: 'YesWeHack', CUSTOM: 'Private' }

const running = computed<boolean>(() => (props.vault.stats?.scans_running ?? 0) > 0)

function run(action: VaultRailAction): void {
  const vault = props.vault

  switch (action) {
    case 'open':     emit('select', vault.id); break
    case 'overview': vaults.setActive(vault.id); void router.push('/'); break
    case 'domain':   void menu.copy(vault.target_domain, 'Domain copied'); break
    case 'program':  window.open(vault.program_url ?? '', '_blank', 'noopener,noreferrer'); break
    case 'attach':   menu.attach('vault', vault.id, vault.name); break
    case 'appearance': ui.open('vaultAppearance', { vaultId: vault.id }); break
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
              :class="{ 'has-picture': picture, 'has-color': !picture && vault.avatar_color }"
              :style="{ '--vault-color': vault.avatar_color ?? undefined }"
              :aria-label="`${vault.name}${running ? ', scan running' : ''}`"
              :aria-current="active ? 'true' : undefined"
              @click="emit('select', vault.id)"
            >
              <img v-if="picture" :src="picture" alt="" class="p-vault-avatar__picture" draggable="false">
              <span v-else class="p-vault-avatar__initials">{{ initials }}</span>
              <span v-if="running" class="p-vault-avatar__running" />
            </button>
          </TooltipTrigger>

          <TooltipContent side="right" :side-offset="12">
            <span class="p-vault-avatar__tip">
              <strong>{{ vault.name }}</strong>
              <span>{{ vault.target_domain }} · {{ PLATFORMS[vault.platform] ?? vault.platform }}</span>
              <span v-if="running" class="p-vault-avatar__tip-live">Scan running</span>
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
  width: 3px;
  height: 0;
  border-radius: 0 3px 3px 0;
  background: color-mix(in srgb, var(--fg) 85%, transparent);
  transform: translateY(-50%);
  transition: height var(--dur) var(--ease-out);
}

.p-vault-avatar:hover .p-vault-avatar__pill {
  height: 12px;
}

.p-vault-avatar.is-active .p-vault-avatar__pill {
  height: 24px;
}

.p-vault-avatar__tile {
  position: relative;
  overflow: visible;
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-4);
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
  box-shadow:
    0 0 0 2px var(--bg-sunken),
    0 0 0 3px color-mix(in srgb, var(--accent) 45%, transparent);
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

.p-vault-avatar__tile.has-color {
  background: var(--vault-color);
  color: #fff;
}

.p-vault-avatar__tile.has-picture {
  background: transparent;
}

.p-vault-avatar__picture {
  width: 100%;
  height: 100%;
  border-radius: inherit;
  object-fit: cover;
}

.p-vault-avatar.is-active .p-vault-avatar__tile.has-color,
.p-vault-avatar.is-active .p-vault-avatar__tile.has-picture {
  background: var(--vault-color, transparent);
  box-shadow: none;
}

.p-vault-avatar__tile.has-color:hover,
.p-vault-avatar__tile.has-picture:hover {
  background: var(--vault-color, transparent);
  color: #fff;
}

.p-vault-avatar__tip-live {
  color: var(--accent-text) !important;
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
