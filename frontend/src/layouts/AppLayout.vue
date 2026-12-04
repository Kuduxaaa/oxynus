<script setup lang="ts">
/**
 * Top-level application chrome: the vault column and channel list
 * (Discord-like: vaults on the edge, the active vault's modules or Home's
 * shared modules beside them), routed page (sidebar and workspace sheet), global command palette, dialogs and toasts.
 *
 * Connects the realtime channel, publishes this window's workspace
 * context, carries out what agents ask this window to show
 * (`useAgentUiActions`) and loads the workspace on start. When the backend cannot be
 * reached it says so instead of showing an empty app. Ctrl/Cmd+K toggles
 * the palette, Ctrl/Cmd+B the sidebar, Ctrl/Cmd+. the agent panel (Ctrl+J would open the browser's downloads) (on
 * every page but the Agent page, which shows the same conversation);
 * it tells the panels which page hosts the agent panel, so the sidebar
 * only yields to a panel that is on screen (`usePanels`).
 * In a narrow window the vault column and channel list become one
 * drawer (`useNavDrawer`), opened from the page's top bar or Ctrl/Cmd+B
 * and closed by its backdrop, Escape or going to another page.
 * Escape closes the palette, the drawer or the finding inspector. A "Skip to content"
 * link, the first stop of Tab, moves focus to the page (`#main`).
 */
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { MotionConfig } from 'motion-v'
import { RouterView, useRoute } from 'vue-router'
import { realtime } from '@/api/realtime'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import { TooltipProvider } from '@/components/ui/tooltip'
import PChannelList from '@/components/shell/PChannelList.vue'
import PVaultRail from '@/components/shell/PVaultRail.vue'
import PCommandPalette from '@/components/organisms/PCommandPalette.vue'
import PToastStack from '@/components/organisms/PToastStack.vue'
import PNewVaultModal from '@/components/organisms/PNewVaultModal.vue'
import PVaultAppearanceModal from '@/components/organisms/PVaultAppearanceModal.vue'
import PNewTargetModal from '@/components/organisms/PNewTargetModal.vue'
import PNewScanModal from '@/components/organisms/PNewScanModal.vue'
import PNewFindingModal from '@/components/organisms/PNewFindingModal.vue'
import PLinkToFindingModal from '@/components/findings/PLinkToFindingModal.vue'
import PExportReview from '@/components/molecules/PExportReview.vue'
import { useExportReviewStore } from '@/stores/exportReview'
import PNewSignatureModal from '@/components/organisms/PNewSignatureModal.vue'
import PTagManager from '@/components/annotations/PTagManager.vue'
import PShortcutsSheet from '@/components/organisms/PShortcutsSheet.vue'
import PHaltBanner from '@/components/organisms/PHaltBanner.vue'
import { useSafetyStore } from '@/stores/safety'
import PAgentPanel from '@/components/agent/PAgentPanel.vue'
import { useFindingsStore } from '@/stores/findings'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { useKeybinding } from '@/composables/useKeybinding'
import { useAgentPanel, useSidebarPanel } from '@/composables/usePanels'
import { useNavDrawer } from '@/composables/useNavDrawer'
import { useViewport } from '@/composables/useViewport'
import { useAgentUiActions } from '@/composables/useAgentUiActions'
import { t } from '@/i18n'
import { useWorkspaceContextPublisher } from '@/composables/useWorkspaceContext'
import { useNavChords } from '@/composables/useNavChords'

const ui = useUiStore()
const vaults = useVaultsStore()
const findings = useFindingsStore()
const proxy = useProxyStore()
const sidebar = useSidebarPanel()
const agentPanel = useAgentPanel()
const safety = useSafetyStore()
const route = useRoute()
const drawer = useNavDrawer()
const { narrow } = useViewport()

watch(() => route.fullPath, () => drawer.close())
watch(narrow, (value) => !value && drawer.close())

const onAgentPage = computed<boolean>(() => route.path === '/agent')
const routed = computed<boolean>(() => route.matched.length > 0)

useWorkspaceContextPublisher()
useNavChords()
useAgentUiActions()

useKeybinding(
  '.',
  (event) => {
    event.preventDefault()

    if (!onAgentPage.value) {
      agentPanel.toggle()
    }
  },
  { metaOrCtrl: true },
)

useKeybinding(
  'k',
  (event) => {
    event.preventDefault()
    ui.togglePalette()
  },
  { metaOrCtrl: true },
)

useKeybinding(
  'b',
  (event) => {
    event.preventDefault()

    if (narrow.value) {
      drawer.toggle()
    } else {
      sidebar.toggle()
    }
  },
  { metaOrCtrl: true },
)

useKeybinding('?', (event) => {
  const target = event.target as HTMLElement | null

  if (event.ctrlKey || event.metaKey || event.altKey || ui.dialog || target?.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target?.tagName ?? '')) {
    return
  }

  event.preventDefault()
  ui.open('shortcuts')
})

useKeybinding('Escape', (event) => {
  const target = event.target as HTMLElement | null

  if (ui.dialog || event.defaultPrevented || target?.closest?.('[role="dialog"], [role="menu"], [role="listbox"]')) {
    return
  }

  if (ui.paletteOpen) {
    ui.closePalette()

    return
  }

  if (drawer.open.value) {
    drawer.close()

    return
  }

  if (findings.inspectedId !== null) {
    findings.inspect(null)
  }
})

onMounted(async () => {
  realtime.connect()

  void safety.load()
  await vaults.load()
  await proxy.loadStatus().catch(() => undefined)
})

onBeforeUnmount(() => realtime.disconnect())

function closeDialog(open: boolean): void {
  if (!open) {
    ui.close()
  }
}

const exportReviews = useExportReviewStore()

/**
 * Move focus past the vault column and channel list to the page, without
 * touching the URL.
 */
function skipToContent(): void {
  document.getElementById('main')?.focus()
}
</script>

<template>
  <MotionConfig reduced-motion="user">
    <TooltipProvider :delay-duration="350" :skip-delay-duration="250">
      <div class="p-app">
        <a class="p-app__skip" href="#main" @click.prevent="skipToContent">{{ t('shell.skip') }}</a>
        <PHaltBanner />
        <div class="p-app__body">
          <div v-if="vaults.error && !vaults.items.length" class="p-app__offline">
            <PEmptyTorii
              :title="t('shell.offline.title')"
              :hint="t('shell.offline.hint', { error: vaults.error })"
            >
              <template #action>
                <PButton variant="primary" @click="vaults.load()">{{ t('common.actions.retry') }}</PButton>
              </template>
            </PEmptyTorii>
          </div>

          <template v-else>
            <div
              id="p-app-nav"
              class="p-app__nav"
              :class="{ 'is-drawer': narrow, 'is-open': narrow && drawer.open.value }"
              :inert="narrow && !drawer.open.value"
            >
              <PVaultRail />
              <PChannelList />
            </div>
            <Transition name="p-app-scrim">
              <div v-if="narrow && drawer.open.value" class="p-app__scrim" aria-hidden="true" @click="drawer.close()" />
            </Transition>
            <RouterView v-slot="{ Component }">
              <component :is="Component" :key="vaults.activeId ?? 0" />
            </RouterView>
            <PAgentPanel v-if="routed && !onAgentPage" />
          </template>
        </div>

        <PCommandPalette />

        <PNewVaultModal v-if="ui.dialog?.name === 'vault'" :open="true" v-bind="ui.dialog.props" @update:open="closeDialog" />
        <PVaultAppearanceModal v-if="ui.dialog?.name === 'vaultAppearance'" :open="true" :vault-id="ui.dialog.props.vaultId as number" @update:open="closeDialog" />
        <PNewTargetModal v-if="ui.dialog?.name === 'target'" :open="true" v-bind="ui.dialog.props" @update:open="closeDialog" />
        <PNewScanModal v-if="ui.dialog?.name === 'scan'" :open="true" v-bind="ui.dialog.props" @update:open="closeDialog" />
        <PNewFindingModal v-if="ui.dialog?.name === 'finding'" :open="true" v-bind="ui.dialog.props" @update:open="closeDialog" />
        <PLinkToFindingModal v-if="ui.dialog?.name === 'linkFinding'" :open="true" :flow-ids="(ui.dialog.props.flowIds as number[]) ?? []" :label="ui.dialog.props.label as string" @update:open="closeDialog" />
        <PNewSignatureModal v-if="ui.dialog?.name === 'signature'" :open="true" v-bind="ui.dialog.props" @update:open="closeDialog" />
        <PTagManager v-if="ui.dialog?.name === 'tags'" :open="true" @update:open="closeDialog" />
        <PShortcutsSheet v-if="ui.dialog?.name === 'shortcuts'" :open="true" @update:open="closeDialog" />

        <PExportReview
          v-if="exportReviews.pending"
          :open="true"
          :description="exportReviews.pending.description"
          :reveal="exportReviews.pending.reveal"
          :noun="exportReviews.pending.noun"
          :load="exportReviews.pending.load"
          @confirm="exportReviews.pending.confirm()"
          @update:open="(value) => !value && exportReviews.close()"
        />

        <PToastStack />
      </div>
    </TooltipProvider>
  </MotionConfig>
</template>

<style scoped>
.p-app {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--fg);
  font-family: var(--font-sans);
  font-size: var(--t-md);
  overflow: hidden;
}

.p-app__body {
  --shell-nav: 304px;

  flex: 1;
  display: flex;
  min-height: 0;
  overflow: hidden;
}

.p-app__skip {
  position: fixed;
  top: 8px;
  left: 8px;
  z-index: 100;
  padding: 8px 14px;
  border-radius: var(--r-2);
  background: var(--bg-elev);
  box-shadow: 0 0 0 2px var(--focus), var(--shadow-2);
  color: var(--fg);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
  transform: translateY(-160%);
  transition: transform var(--dur-fast) var(--ease-out);
}

.p-app__skip:focus {
  transform: none;
  outline: none;
}

.p-app__nav {
  display: contents;
}

.p-app__nav.is-drawer {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 50;
  display: flex;
  max-width: calc(100vw - 48px);
  background: var(--bg);
  box-shadow: 24px 0 80px var(--shade-6);
  transform: translateX(calc(-100% - 24px));
  visibility: hidden;
  transition:
    transform 280ms var(--ease-out),
    visibility 0s linear 280ms;
}

.p-app__nav.is-drawer.is-open {
  transform: none;
  visibility: visible;
  transition: transform 280ms var(--ease-out);
}

.p-app__scrim {
  position: fixed;
  inset: 0;
  z-index: 49;
  background: var(--shade-5);
  backdrop-filter: blur(2px);
}

.p-app-scrim-enter-active,
.p-app-scrim-leave-active {
  transition: opacity 240ms var(--ease-out);
}

.p-app-scrim-enter-from,
.p-app-scrim-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .p-app__nav.is-drawer,
  .p-app__nav.is-drawer.is-open {
    transition: none;
  }
}

.p-app__offline {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
