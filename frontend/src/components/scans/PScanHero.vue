<script setup lang="ts">
/**
 * Top of a scan: engines and target, status, timing and the scanned URL,
 * with cancel, re-run with the same settings, compare with the previous
 * scan, diagnostics download, delete (confirmed in place, findings are
 * kept), a link to the findings and a new scan.
 */

import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { API_BASE } from '@/api/http'
import PScanCompare from './PScanCompare.vue'
import { useVaultsStore } from '@/stores/vaults'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PScanStatusPill from '@/components/molecules/PScanStatusPill.vue'
import type { ScanViewState } from '@/composables/useScanView'
import type { ScanRecord } from '@/types'

interface Props {
  scan:  ScanRecord
  state: ScanViewState
}

defineProps<Props>()

const router = useRouter()
const vaults = useVaultsStore()
const comparing = ref<boolean>(false)

function diagnosticsUrl(scanId: number): string {
  const path = `${API_BASE}/vaults/${vaults.activeId}/scans/${scanId}/diagnostics`

  return path
}
</script>

<template>
  <header class="p-scan-hero">
    <div class="p-scan-hero__text">
      <span class="p-scan-hero__eyebrow">Scan #{{ scan.id }}</span>
      <h1>{{ scan.engines.join(' + ') || 'Scan' }} <span>on</span> {{ scan.target_identifier }}</h1>
      <p>
        <PScanStatusPill :status="scan.status" />
        <span>{{ state.timing.value }}</span>
        <span class="p-scan-hero__dot" />
        <span class="p-scan-hero__url">{{ scan.url }}</span>
      </p>
    </div>

    <Transition name="p-scan-hero-swap" mode="out-in">
      <div v-if="state.confirmingDelete.value" key="confirm" class="p-scan-hero__actions">
        <span class="p-scan-hero__confirm">Delete this scan? Its findings are kept.</span>
        <PButton variant="ghost" :disabled="state.busy.value" @click="state.confirmingDelete.value = false">Keep</PButton>
        <button type="button" class="p-scan-hero__danger" :disabled="state.busy.value" @click="state.remove">Delete scan</button>
      </div>

      <div v-else key="actions" class="p-scan-hero__actions">
        <PButton v-if="state.isLive.value" variant="ghost" :disabled="state.busy.value" @click="state.cancel">
          <template #icon><PIcon name="stop" :size="12" /></template>
          Cancel
        </PButton>
        <PButton v-if="state.isFinished.value" variant="ghost" :disabled="state.busy.value" @click="state.rerun">
          <template #icon><PIcon name="play" :size="12" /></template>
          Re-run
        </PButton>
        <PButton v-if="state.isFinished.value" variant="ghost" @click="comparing = true">Compare</PButton>
        <a v-if="state.isFinished.value" class="p-scan-hero__link" :href="diagnosticsUrl(scan.id)" download>Diagnostics</a>
        <PButton v-if="state.isFinished.value" variant="ghost" @click="state.confirmingDelete.value = true">Delete</PButton>
        <PButton variant="ghost" @click="router.push('/findings')">
          <template #icon><PIcon name="bug" :size="12" /></template>
          Findings
        </PButton>
        <PButton variant="primary" @click="state.newScan">
          <template #icon><PIcon name="plus" :size="12" /></template>
          New scan
        </PButton>
      </div>
    </Transition>

    <PScanCompare v-if="vaults.activeId !== null" v-model:open="comparing" :vault-id="vaults.activeId" :scan-id="scan.id" />
  </header>
</template>

<style scoped>
.p-scan-hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-scan-hero__text {
  min-width: 0;
}

.p-scan-hero__eyebrow {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-scan-hero h1 {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.p-scan-hero h1 span {
  font-weight: 500;
  color: var(--fg-faint);
}

.p-scan-hero p {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin: 8px 0 0;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-scan-hero__dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-scan-hero__url {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg-muted);
}

.p-scan-hero__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-scan-hero__confirm {
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-scan-hero__danger {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--on-solid);
  background: var(--danger-solid);
}

.p-scan-hero-swap-enter-active,
.p-scan-hero-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-scan-hero-swap-enter-from,
.p-scan-hero-swap-leave-to {
  opacity: 0;
  transform: translateX(6px);
}

.p-scan-hero__link {
  display: inline-flex;
  align-items: center;
  height: 32px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-decoration: none;
}

.p-scan-hero__link:hover,
.p-scan-hero__link:focus-visible {
  background: var(--hover);
  color: var(--fg);
}
</style>
