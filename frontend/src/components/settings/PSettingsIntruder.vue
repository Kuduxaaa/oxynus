<script setup lang="ts">
/**
 * What agents connected over MCP may do with Intruder: run attacks within
 * the agent quotas, or only create and estimate them. Saved on the
 * backend at once; agents cannot change it.
 */

import { onMounted, ref } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import type { IntruderSettings } from '@/api/intruderTypes'
import { intruderApi } from '@/api/resources'
import { useUiStore } from '@/stores/ui'

type AgentMode = IntruderSettings['agents']

const TEXT = 'Agents can build Intruder attacks over MCP. Decide whether they may also send them; agent attacks are capped at 10,000 requests and 10 per second, inside the vault scope.'

const CHOICES: Choice<AgentMode>[] = [
  { value: 'allowed', title: 'Run attacks', text: 'Agents create, estimate, start, pause and cancel attacks within the agent quotas.', recommended: true },
  { value: 'preview', title: 'Plan only',   text: 'Agents create and estimate attacks; only you can start them.' },
]

const ui = useUiStore()

const mode = ref<AgentMode | null>(null)
const saving = ref<boolean>(false)

onMounted(async () => {
  try {
    mode.value = (await intruderApi.settings()).agents
  } catch (error) {
    ui.fail(error)
  }
})

async function save(value: AgentMode): Promise<void> {
  const previous = mode.value

  mode.value = value
  saving.value = true

  try {
    mode.value = (await intruderApi.saveSettings({ agents: value })).agents
    ui.notify(value === 'allowed' ? 'Agents may run Intruder attacks' : 'Agents may only plan Intruder attacks')
  } catch (error) {
    mode.value = previous
    ui.fail(error)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <PSettingsCard icon="crosshair" title="Agents and Intruder" :text="TEXT">
    <PChoiceList v-if="mode" :model-value="mode" :choices="CHOICES" label="What agents may do with Intruder" :disabled="saving" @update:model-value="save" />
    <span v-else class="phantom-skeleton p-settings-intruder__loading" aria-hidden="true" />
  </PSettingsCard>
</template>

<style scoped>
.p-settings-intruder__loading {
  height: 120px;
  border-radius: var(--r-3);
}
</style>
