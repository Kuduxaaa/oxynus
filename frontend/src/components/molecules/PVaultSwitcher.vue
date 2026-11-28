<script setup lang="ts">
/**
 * Name of the active vault at the top of the sidebar, opening a menu to
 * switch vaults, create one, or see them all.
 *
 * The vault is the context of every page, so it is always in view and
 * one click away from changing.
 */

import { useRouter } from 'vue-router'
import PIcon from '../atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { t } from '@/i18n'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

const router = useRouter()
const ui = useUiStore()
const vaults = useVaultsStore()

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-vault-switcher">
        <span class="p-vault-switcher__name">{{ vaults.active?.name ?? t('shell.vaults.none') }}</span>
        <PIcon name="chevrons-up-down" :size="14" class="p-vault-switcher__chev" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="start" :side-offset="6" class="w-60">
      <DropdownMenuLabel class="p-vault-switcher__label">{{ t('shell.vaults.title') }}</DropdownMenuLabel>

      <DropdownMenuItem
        v-for="vault in vaults.items"
        :key="vault.id"
        class="gap-2.5"
        @select="vaults.setActive(vault.id)"
      >
        <span class="p-vault-switcher__badge">{{ initials(vault.name) }}</span>
        <span class="flex-1 truncate">{{ vault.name }}</span>
        <PIcon v-if="vault.id === vaults.activeId" name="check" :size="14" class="text-fg-muted" />
      </DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />

      <DropdownMenuItem class="gap-2.5" @select="ui.open('vault')">
        <PIcon name="plus" :size="14" />
        {{ t('shell.vaults.create') }}
      </DropdownMenuItem>

      <DropdownMenuItem class="gap-2.5" @select="router.push('/')">
        <PIcon name="vault" :size="14" />
        {{ t('shell.vaults.all') }}
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-vault-switcher {
  display: flex;
  align-items: center;
  gap: 8px;
  max-width: 100%;
  height: 36px;
  padding: 0 8px;
  border-radius: var(--r-2);
  color: var(--fg);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-vault-switcher:hover,
.p-vault-switcher[data-state='open'] {
  background: var(--hover);
}

.p-vault-switcher__name {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-vault-switcher__chev {
  flex-shrink: 0;
  color: var(--fg-faint);
}

.p-vault-switcher__label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-vault-switcher__badge {
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: var(--surface-3);
  font-size: 10px;
  font-weight: 600;
  color: var(--fg-muted);
}
</style>
