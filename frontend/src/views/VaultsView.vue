<script setup lang="ts">
/**
 * The overview of the active vault, the hub that connects its scope,
 * targets, findings, captured traffic and payloads. Every figure comes
 * from the backend. Other vaults are reached from the vault column, not
 * listed here.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PVaultActivity from '@/components/vaults/PVaultActivity.vue'
import PVaultHero from '@/components/vaults/PVaultHero.vue'
import PVaultPulse from '@/components/vaults/PVaultPulse.vue'
import PVaultScope from '@/components/vaults/PVaultScope.vue'
import PVaultEngagement from '@/components/vaults/PVaultEngagement.vue'
import PVaultExecutive from '@/components/vaults/PVaultExecutive.vue'
import PVaultDataPolicy from '@/components/vaults/PVaultDataPolicy.vue'
import PVaultSessions from '@/components/vaults/PVaultSessions.vue'
import PVaultTraffic from '@/components/vaults/PVaultTraffic.vue'
import { useVaultPulse } from '@/composables/useVaultPulse'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

const vaults = useVaultsStore()
const ui = useUiStore()

const activeId = computed<number | null>(() => vaults.activeId)

/**
 * Build the sample lab vault to explore Phantom with.
 */
async function sample(): Promise<void> {
  try {
    await vaults.createSample()
    ui.notify('Sample lab created: start with its note')
  } catch (error) {
    ui.fail(error)
  }
}
const pulse = useVaultPulse(activeId)
</script>

<template>
  <PMainPanel>
    <Transition name="p-vault-swap" mode="out-in">
      <div v-if="vaults.active" :key="vaults.active.id" class="p-vault">
        <PVaultHero :vault="vaults.active" />

        <PVaultPulse
          :vault="vaults.active"
          :requests="pulse.requests.value"
          :hosts="pulse.hosts.value.length"
          :collections="pulse.collections.value"
        />

        <div class="p-vault__grid">
          <div class="p-vault__main">
            <div class="p-vault__card">
              <PVaultScope :vault="vaults.active" />
            </div>

            <div class="p-vault__card">
              <PVaultEngagement :vault-id="vaults.active.id" />
            </div>

            <div class="p-vault__card">
              <PVaultSessions :vault-id="vaults.active.id" />
            </div>

            <div class="p-vault__card">
              <PVaultDataPolicy :vault-id="vaults.active.id" />
            </div>
          </div>

          <div class="p-vault__side">
            <div class="p-vault__card">
              <PVaultExecutive :vault-id="vaults.active.id" />
            </div>

            <div class="p-vault__card">
              <PVaultTraffic :hosts="pulse.topHosts.value" :loading="pulse.loading.value" />
            </div>

            <div class="p-vault__card">
              <PVaultActivity />
            </div>
          </div>
        </div>
      </div>

      <PEmptyTorii v-else-if="vaults.error" title="Cannot load vaults" :hint="vaults.error">
        <template #action>
          <PButton variant="secondary" @click="vaults.load()">
            <template #icon><PIcon name="refresh" :size="12" /></template>
            Retry
          </PButton>
        </template>
      </PEmptyTorii>

      <PEmptyTorii
        v-else-if="vaults.loaded && !vaults.items.length"
        title="No vaults yet"
        hint="A vault holds one program: its scope, targets, captured traffic, payloads and findings."
      >
        <template #action>
          <PButton variant="accent" @click="ui.open('vault')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            New vault
          </PButton>
          <PButton variant="ghost" @click="sample">Explore a sample vault</PButton>
        </template>
      </PEmptyTorii>

      <PEmptyTorii v-else-if="vaults.loaded" title="No vault selected" hint="Choose a program from the list to begin." />
    </Transition>
  </PMainPanel>
</template>

<style scoped>
.p-vault {
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 28px;
  padding: 36px 40px 64px;
}

.p-vault > * {
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
}

.p-vault__grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.p-vault__main {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.p-vault__side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.p-vault__card {
  padding: 20px 22px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 var(--sheen);
}

.p-vault-swap-enter-active,
.p-vault-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur-slow) var(--ease-out);
}

.p-vault-swap-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.p-vault-swap-leave-to {
  opacity: 0;
}

@media (max-width: 1000px) {
  .p-vault__grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 639.98px) {
  .p-vault {
    gap: 16px;
    padding: 16px 12px 40px;
  }

  .p-vault__card {
    padding: 16px 14px;
  }
}
</style>
