<script setup lang="ts">
/**
 * Settings → AI & Agents: everything AI in one module. A fixed head
 * (title, the Add connection action, the tabs) over a body that is the
 * only thing that scrolls. Tabs: Overview (state at a glance and what to
 * do next), Connections (model providers and external agents in one
 * list), Access (what each may do, and the rules no grant overrides)
 * and Activity (audit trail and model usage).
 *
 * AI access is global: providers and agents work across every vault.
 * The module loads the connection data once and owns the one composer
 * every flow opens in.
 */

import { computed, onMounted, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PTargetTabs, { type TargetTab } from '@/components/targets/PTargetTabs.vue'
import { provideAiComposer } from '@/composables/useAiComposer'
import { useConnectionsStore } from '@/stores/connections'
import { useMcpSwitchStore } from '@/stores/mcpSwitch'
import { useProvidersStore } from '@/stores/providers'
import { AI_TABS, type AddStart, type AiTab } from '@/utils/settingsSections'
import PAiAccess from './PAiAccess.vue'
import PAiActivity from './PAiActivity.vue'
import PAiComposer from './PAiComposer.vue'
import PAiConnections from './PAiConnections.vue'
import PAiOverview from './PAiOverview.vue'
import './ai.css'

interface Props {
  tab: AiTab
  add: AddStart | null
}

const props = defineProps<Props>()

const emit = defineEmits<{ tab: [tab: AiTab]; opened: [] }>()

const connections = useConnectionsStore()
const providers = useProvidersStore()
const mcp = useMcpSwitchStore()
const composer = provideAiComposer()

const count = computed<number>(() => providers.items.length + connections.tokens.filter((token) => token.status !== 'revoked').length)

const tabs = computed<TargetTab<AiTab>[]>(() => AI_TABS.map((item) => ({
  id:    item.id,
  label: item.label,
  ...(item.id === 'connections' && connections.loaded ? { count: count.value } : {}),
})))

const active = computed<AiTab>({
  get: () => props.tab,
  set: (value) => emit('tab', value),
})

const ready = computed<boolean>(() => connections.loaded && providers.loaded)

onMounted(() => {
  void connections.load()
  void providers.load()

  if (!mcp.state) {
    void mcp.load()
  }
})

watch(() => props.add, (start) => {
  if (start) {
    composer.add(start)
    emit('opened')
  }
}, { immediate: true })
</script>

<template>
  <div class="p-page p-ai">
    <header class="p-page__head">
      <div class="p-ai__title">
        <div>
          <h1>AI &amp; Agents</h1>
          <p>Models Phantom talks to and agents that connect to Phantom, what they may do, and what they did. Applies to every vault.</p>
        </div>

        <PButton variant="accent" size="md" @click="composer.add()">
          <template #icon><PIcon name="plus" :size="14" /></template>
          Add connection
        </PButton>
      </div>

      <PTargetTabs v-model="active" :tabs="tabs" />
    </header>

    <div class="p-page__body">
      <p v-if="connections.error && !connections.loaded" class="p-conn-error" role="alert">
        Could not load AI connections: {{ connections.error }}
        <PButton variant="ghost" size="sm" @click="connections.load()">Retry</PButton>
      </p>

      <div v-else-if="!ready" class="phantom-skeleton p-conn-loading" role="status" aria-busy="true" aria-label="Loading" />

      <template v-else>
        <PAiOverview v-if="tab === 'overview'" @tab="(next) => emit('tab', next)" />
        <PAiConnections v-else-if="tab === 'connections'" />
        <PAiAccess v-else-if="tab === 'access'" />
        <PAiActivity v-else />
      </template>
    </div>

    <PAiComposer />
  </div>
</template>
