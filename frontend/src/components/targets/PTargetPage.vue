<script setup lang="ts">
/**
 * One target's page: hero, pulse row, section tabs, and the active
 * section (overview, assets, findings, scans, notes).
 *
 * The overview and the notes section carry the target's research
 * annotations: bookmark, tags and an autosaved note.
 */

import { computed, ref, toRef, watch } from 'vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PObjectAnnotations from '@/components/annotations/PObjectAnnotations.vue'
import PObjectNotes from '@/components/notes/PObjectNotes.vue'
import PTargetDetails from './PTargetDetails.vue'
import PTargetFindings from './PTargetFindings.vue'
import PTargetHero from './PTargetHero.vue'
import PTargetPulse from './PTargetPulse.vue'
import PTargetScans from './PTargetScans.vue'
import PTargetTabs, { type TargetTab } from './PTargetTabs.vue'
import { useTargetDetail } from '@/composables/useTargetDetail'
import type { Target } from '@/types'

type TabId = 'overview' | 'assets' | 'findings' | 'scans' | 'notes'

interface Props {
  target: Target
}

const props = defineProps<Props>()

const detail = useTargetDetail(toRef(props, 'target'))

const tab = ref<TabId>('overview')

watch(() => props.target.id, () => {
  tab.value = 'overview'
})

const tabs = computed<TargetTab<TabId>[]>(() => [
  { id: 'overview', label: 'Overview' },
  { id: 'assets',   label: 'Assets' },
  { id: 'findings', label: 'Findings', count: detail.targetFindings.value.length },
  { id: 'scans',    label: 'Scans',    count: detail.targetScans.value.length },
  { id: 'notes',    label: 'Notes' },
])
</script>

<template>
  <div class="p-target">
    <PTargetHero
      :target="target"
      :can-open="Boolean(detail.openUrl.value)"
      :scanned="detail.targetScans.value.length > 0"
      @open="detail.openInBrowser"
      @rescan="detail.rescan"
      @scan="detail.runScan"
    />

    <PTargetPulse :target="target" :scans="detail.targetScans.value.length" :mix="detail.mix.value" @tab="(id) => (tab = id)" />

    <PTargetTabs v-model="tab" :tabs="tabs" />

    <Transition name="p-target-swap" mode="out-in">
      <div v-if="tab === 'overview'" key="overview" class="p-target__grid">
        <div class="p-target__column">
          <div class="p-target__card" data-region="target-annotations">
            <h2 class="p-target__label">Bookmark, tags and note</h2>
            <PObjectAnnotations kind="target" :object-id="target.id" />
          </div>

          <div class="p-target__card">
            <PObjectNotes kind="target" :id="target.id" :label="target.identifier" />
          </div>

          <div class="p-target__card">
            <PTargetDetails :target="target" />
          </div>
        </div>

        <div class="p-target__card">
          <h2 class="p-target__label">Latest findings</h2>
          <PTargetFindings
            :findings="detail.targetFindings.value"
            :limit="6"
            @inspect="detail.inspectFinding"
            @all="tab = 'findings'"
          />
        </div>
      </div>

      <div v-else-if="tab === 'findings'" key="findings" class="p-target__card">
        <PTargetFindings :findings="detail.targetFindings.value" @inspect="detail.inspectFinding" />
      </div>

      <div v-else-if="tab === 'scans'" key="scans" class="p-target__card">
        <PTargetScans :scans="detail.targetScans.value" @open="detail.openScan" @scan="detail.runScan" />
      </div>

      <div v-else-if="tab === 'assets'" key="assets" class="p-target__card">
        <PEmptyTorii title="No asset inventory yet" hint="Asset inventory is not built yet; it is on the roadmap." />
      </div>

      <div v-else key="notes" class="p-target__card" data-region="target-notes">
        <h2 class="p-target__label">Bookmark, tags and note</h2>
        <PObjectAnnotations kind="target" :object-id="target.id" />
        <PObjectNotes class="p-target__notes" kind="target" :id="target.id" :label="target.identifier" />
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.p-target {
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 32px 40px 64px;
}

.p-target > * {
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
}

.p-target__grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr);
  gap: 16px;
  align-items: start;
}

.p-target__column {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.p-target__card {
  padding: 20px 22px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 rgba(255, 255, 255, 0.03);
}

.p-target__label {
  margin: 0 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-target-swap-enter-active,
.p-target-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur-slow) var(--ease-out);
}

.p-target-swap-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.p-target-swap-leave-to {
  opacity: 0;
}

@media (max-width: 1100px) {
  .p-target__grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
.p-target__notes {
  margin-top: 20px;
}
</style>
