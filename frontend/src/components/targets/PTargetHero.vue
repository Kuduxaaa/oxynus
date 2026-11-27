<script setup lang="ts">
/**
 * Top of a target's page: breadcrumb, its identifier, type, IP and risk,
 * and the actions that start research on it (PTargetActions).
 */

import { useRouter } from 'vue-router'
import PRiskMeter from '@/components/atoms/PRiskMeter.vue'
import PTargetTypeGlyph from '@/components/molecules/PTargetTypeGlyph.vue'
import PTargetActions from './PTargetActions.vue'
import type { Target } from '@/types'
import { useVaultsStore } from '@/stores/vaults'

interface Props {
  target:   Target
  canOpen:  boolean
  scanned:  boolean
}

defineProps<Props>()

const emit = defineEmits<{
  open:   []
  rescan: []
  scan:   []
}>()

const vaults = useVaultsStore()
const router = useRouter()
</script>

<template>
  <header class="p-target-hero">
    <nav class="p-target-hero__trail" aria-label="Breadcrumb">
      <button type="button" @click="router.push('/')">{{ vaults.active?.name ?? 'Vault' }}</button>
      <span>/</span>
      <span>Targets</span>
    </nav>

    <div class="p-target-hero__row">
      <div class="p-target-hero__identity">
        <span class="p-target-hero__glyph"><PTargetTypeGlyph :type="target.target_type" /></span>

        <div class="p-target-hero__text">
          <h1 :title="target.identifier">{{ target.identifier }}</h1>
          <p>
            <span>{{ target.target_type.toLowerCase() }}</span>
            <template v-if="target.ip_address">
              <span class="p-target-hero__dot" />
              <span class="p-target-hero__mono">{{ target.ip_address }}</span>
            </template>
            <span class="p-target-hero__dot" />
            <span class="p-target-hero__risk">risk <PRiskMeter :score="target.risk_score" :width="56" /></span>
          </p>
        </div>
      </div>

      <PTargetActions :target="target" :can-open="canOpen" :scanned="scanned" @open="emit('open')" @rescan="emit('rescan')" @scan="emit('scan')" />
    </div>
  </header>
</template>

<style scoped>
.p-target-hero {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.p-target-hero__trail {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-target-hero__trail button {
  color: var(--fg-subtle);
  transition: color var(--dur-fast) var(--ease);
}

.p-target-hero__trail button:hover {
  color: var(--fg);
}

.p-target-hero__row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-target-hero__identity {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}

.p-target-hero__glyph {
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-4);
  background: var(--surface-3);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 rgba(255, 255, 255, 0.04);
}

.p-target-hero__glyph :deep(.p-target-type-glyph) {
  width: 100%;
  height: 100%;
  background: transparent;
}

.p-target-hero__glyph :deep(svg) {
  width: 20px;
  height: 20px;
}

.p-target-hero__text {
  min-width: 0;
}

.p-target-hero__text h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-target-hero__text p {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--fg-subtle);
}

.p-target-hero__mono {
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-target-hero__risk {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.p-target-hero__dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--fg-faint);
}
</style>
