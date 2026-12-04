<script setup lang="ts">
/**
 * The vault column on the left edge of the window.
 *
 * On top the torii opens Home, the modules shared across vaults
 * (Programs, Signatures, Skills, Payloads, the agent); clicked again
 * while Home is open, it shows or hides the channel list. Below it every
 * vault is a tile (`PVaultAvatar`): clicking one makes it the active
 * vault and, from Home, opens the module last used in a vault. "+"
 * creates a vault. At the bottom are notifications and Settings, which
 * carries a mark while Diagnostics finds a warning or a failure.
 */

import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PToriiMark from '@/components/atoms/PToriiMark.vue'
import PNotifications from '@/components/molecules/PNotifications.vue'
import PRailButton from '@/components/molecules/PRailButton.vue'
import PVaultAvatar from '@/components/shell/PVaultAvatar.vue'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useArrowNavigation } from '@/composables/useArrowNavigation'
import { useSidebarPanel } from '@/composables/usePanels'
import { useShellPlace } from '@/composables/useShellPlace'
import { t } from '@/i18n'
import { useDiagnosticsStore } from '@/stores/diagnostics'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { SETTINGS } from '@/utils/navItems'

const route = useRoute()
const router = useRouter()
const ui = useUiStore()
const vaults = useVaultsStore()
const diagnostics = useDiagnosticsStore()
const place = useShellPlace()
const sidebar = useSidebarPanel()

const onSettings = computed<boolean>(() => route.path.startsWith(SETTINGS.path))

const settingsLabel = computed<string>(() => (diagnostics.attention ? t('shell.rail.settingsAttention', { state: t(`settings.diagnostics.state.${diagnostics.attention}`) }) : SETTINGS.label))

/**
 * Make a vault active; from Home or Settings, go back to the vault
 * module used last.
 */
function select(id: number): void {
  vaults.setActive(id)

  if (place.home.value) {
    void router.push(place.lastVaultPath.value)
  }
}

/**
 * Open Home at the shared module used last; when Home is already on
 * screen, show or hide the channel list instead.
 */
function openHome(): void {
  if (place.home.value && !onSettings.value) {
    sidebar.toggle()

    return
  }

  void router.push(place.lastHomePath.value)
}

/**
 * Open Settings, at Diagnostics while something is wrong.
 */
function openSettings(): void {
  void router.push(diagnostics.attention ? { path: SETTINGS.path, query: { section: 'diagnostics' } } : SETTINGS.path)
}

onMounted(() => diagnostics.watchHealth())

const railRoot = ref<HTMLElement | null>(null)

useArrowNavigation(railRoot, 'button')
</script>

<template>
  <nav ref="railRoot" class="p-vault-rail" :aria-label="t('shell.channels.vaults')">
    <div class="p-vault-rail__home" :class="{ 'is-active': place.home.value && !onSettings }">
      <span class="p-vault-rail__pill" aria-hidden="true" />

      <Tooltip>
        <TooltipTrigger as-child>
          <button
            type="button"
            class="p-vault-rail__torii"
            :aria-label="t('shell.channels.home')"
            :aria-current="place.home.value && !onSettings ? 'page' : undefined"
            @click="openHome"
          >
            <PToriiMark :size="22" />
          </button>
        </TooltipTrigger>

        <TooltipContent side="right" :side-offset="12">{{ t('shell.channels.home') }} · {{ t('shell.channels.homeSub') }}</TooltipContent>
      </Tooltip>
    </div>

    <span class="p-vault-rail__sep" />

    <div class="p-vault-rail__list">
      <div class="p-vault-rail__tiles" role="list">
        <PVaultAvatar
          v-for="vault in vaults.items"
          :key="vault.id"
          role="listitem"
          :vault="vault"
          :active="!place.home.value && vault.id === vaults.activeId"
          @select="select"
        />
      </div>

      <div class="p-vault-rail__add-wrap">
        <Tooltip>
          <TooltipTrigger as-child>
            <button type="button" class="p-vault-rail__add" :aria-label="t('shell.channels.addVault')" @click="ui.open('vault')">
              <PIcon name="plus" :size="18" />
            </button>
          </TooltipTrigger>

          <TooltipContent side="right" :side-offset="12">{{ t('shell.channels.addVault') }}</TooltipContent>
        </Tooltip>
      </div>
    </div>

    <div class="p-vault-rail__foot">
      <PNotifications />

      <PRailButton :label="settingsLabel" :shortcut="SETTINGS.shortcut" :active="onSettings" @click="openSettings">
        <span class="p-vault-rail__badged">
          <PIcon :name="SETTINGS.icon" :size="18" />
          <span v-if="diagnostics.attention" class="p-vault-rail__mark" :class="`is-${diagnostics.attention}`" />
        </span>
      </PRailButton>
    </div>
  </nav>
</template>

<style scoped>
.p-vault-rail {
  width: 60px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 0 10px;
  background: var(--bg-sunken);
  box-shadow: inset -1px 0 0 var(--line-soft);
}

.p-vault-rail__home {
  position: relative;
  width: 100%;
  display: flex;
  justify-content: center;
}

.p-vault-rail__pill {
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

.p-vault-rail__home:hover .p-vault-rail__pill {
  height: 12px;
}

.p-vault-rail__home.is-active .p-vault-rail__pill {
  height: 24px;
}

.p-vault-rail__torii {
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-4);
  background: var(--surface-2);
  transition:
    border-radius var(--dur) var(--ease-out),
    background-color var(--dur-fast) var(--ease);
}

.p-vault-rail__torii:hover,
.p-vault-rail__home.is-active .p-vault-rail__torii {
  border-radius: var(--r-4);
  background: var(--surface-3);
}

.p-vault-rail__torii:focus-visible,
.p-vault-rail__add:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px var(--focus);
}

.p-vault-rail__sep {
  width: 28px;
  height: 2px;
  margin: 10px 0;
  border-radius: 1px;
  background: var(--line);
  flex-shrink: 0;
}

.p-vault-rail__list {
  flex: 1;
  min-height: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 2px 0 8px;
  overflow-y: auto;
  scrollbar-width: none;
}

.p-vault-rail__tiles {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.p-vault-rail__list::-webkit-scrollbar {
  display: none;
}

.p-vault-rail__add-wrap {
  display: flex;
  justify-content: center;
  width: 100%;
}

.p-vault-rail__add {
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-4);
  color: var(--fg-faint);
  box-shadow: inset 0 0 0 1px var(--line);
  transition:
    border-radius var(--dur) var(--ease-out),
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-vault-rail__add:hover {
  border-radius: var(--r-4);
  background: var(--accent-soft);
  color: var(--accent-text);
}

.p-vault-rail__foot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding-top: 8px;
}

.p-vault-rail__badged {
  position: relative;
  display: inline-flex;
}

.p-vault-rail__mark {
  position: absolute;
  top: -3px;
  right: -4px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px var(--bg-sunken);
}

.p-vault-rail__mark.is-warn {
  background: var(--warn);
}

.p-vault-rail__mark.is-fail {
  background: var(--err);
}
</style>
