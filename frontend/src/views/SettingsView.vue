<script setup lang="ts">
/**
 * Workstation settings that are not tied to one module: today, who sees
 * captured secrets (AI agents over MCP, downloads and exports). Proxy
 * listener and TLS settings stay in the Proxy module.
 */

import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PSettingsAgents from '@/components/settings/PSettingsAgents.vue'
import PSettingsExports from '@/components/settings/PSettingsExports.vue'
import PSettingsIntruder from '@/components/settings/PSettingsIntruder.vue'
import { useRedactionStore } from '@/stores/redaction'

const redaction = useRedactionStore()
const router = useRouter()

onMounted(() => {
  void redaction.load()
})
</script>

<template>
  <PSecondaryNav title="Settings" footer="Saved on the backend">
    <PNavRow label="Privacy" sub="Agents, downloads" active />
    <PNavRow label="Proxy and TLS" sub="Listener, CA, upstream" @click="router.push({ path: '/proxy', query: { tool: 'settings' } })" />
  </PSecondaryNav>

  <PMainPanel>
    <div class="p-settings-view">
      <header class="p-settings-view__head">
        <h1>Settings</h1>
        <p>Phantom masks captured credentials on screen. Here you decide what leaves the screen.</p>
      </header>

      <section class="p-settings-view__section">
        <h2>Privacy</h2>

        <template v-if="redaction.policy">
          <PSettingsAgents />
          <PSettingsExports />
          <PSettingsIntruder />
        </template>

        <div v-else-if="redaction.loadError" class="p-settings-view__error">
          Could not load the redaction policies: {{ redaction.loadError }}
          <button type="button" @click="redaction.load()">Retry</button>
        </div>

        <div v-else class="p-settings-view__loading" role="status" aria-busy="true" aria-label="Loading">
          <span class="phantom-skeleton" aria-hidden="true" />
          <span class="phantom-skeleton" aria-hidden="true" />
        </div>
      </section>
    </div>
  </PMainPanel>
</template>

<style scoped>
.p-settings-view {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.p-settings-view__head,
.p-settings-view__section {
  max-width: 760px;
  margin: 0 auto;
  padding: 0 28px;
}

.p-settings-view__head {
  padding-top: 36px;
  padding-bottom: 8px;
}

.p-settings-view__head h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.p-settings-view__head p {
  margin: 6px 0 0;
  font-size: 13.5px;
  color: var(--fg-subtle);
}

.p-settings-view__section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-top: 24px;
  padding-bottom: 120px;
}

.p-settings-view__section h2 {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-settings-view__error {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12.5px;
  color: var(--err);
}

.p-settings-view__error button {
  font-weight: 600;
  color: var(--fg);
}

.p-settings-view__loading {
  display: grid;
  gap: 16px;
}

.p-settings-view__loading span {
  height: 220px;
  border-radius: var(--r-4);
}
</style>
