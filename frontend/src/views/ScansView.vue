<script setup lang="ts">
/**
 * Scans: the vault's scan history, and the active scan's progress and
 * live log. Everything comes from the scans store, which merges the API
 * backfill with realtime events. Each history row has a right-click
 * menu (`PScanRowMenu`).
 */

import { computed, onMounted, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PRunningPulse from '@/components/atoms/PRunningPulse.vue'
import type { IconName } from '@/components/icons/icon-paths'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PScanHero from '@/components/scans/PScanHero.vue'
import PScanSchedules from '@/components/scans/PScanSchedules.vue'
import PScanRetention from '@/components/scans/PScanRetention.vue'
import PScanLog from '@/components/scans/PScanLog.vue'
import PScanProgress from '@/components/scans/PScanProgress.vue'
import PScanRowMenu from '@/components/scans/PScanRowMenu.vue'
import { LIVE, useScanView } from '@/composables/useScanView'
import { useScansStore } from '@/stores/scans'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import type { ScanRecord, ScanStatus } from '@/types'
import { fmtRel } from '@/utils/time'

const STATUS_ICON: Partial<Record<ScanStatus, IconName>> = {
  COMPLETED: 'check',
  FAILED:    'close',
  CANCELLED: 'stop',
  PAUSED:    'pause',
}

const scans = useScansStore()
const targets = useTargetsStore()
const ui = useUiStore()

const state = useScanView()

const footer = computed<string>(() => `${scans.running.length} active · ${scans.items.length} total`)

function historySub(item: ScanRecord): string {
  if (item.status === 'RUNNING') {
    const progress = Object.values(scans.progress[item.id] ?? {})
    const done = progress.reduce((sum, stage) => sum + stage.done, 0)
    const total = progress.reduce((sum, stage) => sum + stage.total, 0)

    return total ? `Running ${done}/${total}` : 'Running'
  }

  if (item.status === 'QUEUED') {
    return `Queued · ${fmtRel(item.created_at)}`
  }

  const findings = item.findings_count ? ` · ${item.findings_count} found` : ''

  return `${item.status.charAt(0)}${item.status.slice(1).toLowerCase()} · ${fmtRel(item.completed_at ?? item.created_at)}${findings}`
}

function select(id: number): void {
  if (id === scans.activeId && scans.logs[id]) {
    return
  }

  scans.open(id).catch((error: unknown) => ui.fail(error))
}

watch(() => scans.items.length, () => {
  if (scans.activeId === null && scans.items[0]) {
    select(scans.items[0].id)
  }
}, { immediate: true })

onMounted(() => {
  if (scans.activeId !== null && scans.logs[scans.activeId] === undefined) {
    select(scans.activeId)
  }
})

const scheduleVersion = ref<number>(0)
</script>

<template>
  <PSecondaryNav title="Scan history" :footer="footer">
    <PScanRowMenu v-for="item in scans.items" :key="item.id" v-slot="{ onKey }" :scan="item" :height="44" @open="select(item.id)">
      <PNavRow
        :active="item.id === scans.activeId"
        :label="`${item.target_identifier || 'target'} · #${item.id}`"
        :sub="historySub(item)"
        @click="select(item.id)"
        @keydown="onKey"
      >
        <template #leading>
          <PRunningPulse v-if="LIVE.includes(item.status)" :paused="item.status === 'QUEUED'" />
          <PIcon v-else :name="STATUS_ICON[item.status] ?? 'dot'" :size="12" />
        </template>
      </PNavRow>
    </PScanRowMenu>

    <PScanSchedules :version="scheduleVersion" />

    <PScanRetention class="p-scans__retention" />
  </PSecondaryNav>

  <PMainPanel>
    <Transition name="p-scan-swap" mode="out-in">
      <div v-if="state.scan.value" :key="state.scan.value.id" class="p-scan">
        <PScanHero :scan="state.scan.value" :state="state" @scheduled="scheduleVersion += 1" />

        <div class="p-scan__card">
          <PScanProgress :scan="state.scan.value" :state="state" />
        </div>

        <PScanLog :lines="state.lines.value" :live="state.isLive.value" :scan-id="state.scan.value.id" />
      </div>

      <PEmptyTorii as="h1"
        v-else-if="!scans.loading && !scans.items.length"
        title="No scans yet"
        :hint="targets.items.length
          ? 'Crawl a target and run signatures against what it finds. Output streams here live.'
          : 'Scans run against targets. Add one to this vault to get started.'"
      >
        <template #action>
          <PButton v-if="targets.items.length" variant="accent" @click="ui.open('scan')">
            <template #icon><PIcon name="scan" :size="12" /></template>
            Start a scan
          </PButton>
          <PButton v-else variant="accent" @click="ui.open('target')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            Add a target first
          </PButton>
        </template>
      </PEmptyTorii>

      <PEmptyTorii as="h1" v-else-if="!scans.loading" title="Select a scan" hint="Pick a scan from the history to see its output." />
    </Transition>
  </PMainPanel>
</template>

<style scoped>
.p-scan {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 32px 40px 28px;
}

.p-scan > * {
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
}

.p-scan__card {
  padding: 20px 22px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 var(--sheen);
}

.p-scan-swap-enter-active,
.p-scan-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur-slow) var(--ease-out);
}

.p-scan-swap-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.p-scan-swap-leave-to {
  opacity: 0;
}

@media (max-width: 639.98px) {
  .p-scan {
    padding-left: 14px;
    padding-right: 14px;
  }
}
</style>
