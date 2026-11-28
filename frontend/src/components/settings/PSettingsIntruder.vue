<script setup lang="ts">
/**
 * What agents connected over MCP may do with Intruder: run attacks within
 * the agent quotas, or only create and estimate them. Saved on the
 * backend at once; agents cannot change it.
 */

import { computed, onMounted, ref } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import type { IntruderSettings } from '@/api/intruderTypes'
import { intruderApi } from '@/api/resources'
import { t } from '@/i18n'
import { formatNumber } from '@/i18n/format'
import { useUiStore } from '@/stores/ui'

type AgentMode = IntruderSettings['agents']

const TEXT = computed<string>(() => t('settings.intruder.text', { requests: formatNumber(10_000), rate: formatNumber(10) }))

const CHOICES = computed<Choice<AgentMode>[]>(() => [
  { value: 'allowed', title: t('settings.intruder.allowed'), text: t('settings.intruder.allowedText'), recommended: true },
  { value: 'preview', title: t('settings.intruder.preview'), text: t('settings.intruder.previewText') },
])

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
    ui.notify(value === 'allowed' ? t('settings.intruder.savedAllow') : t('settings.intruder.savedPlan'))
  } catch (error) {
    mode.value = previous
    ui.fail(error)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <PSettingsCard icon="crosshair" :title="t('settings.intruder.title')" :text="TEXT">
    <PChoiceList v-if="mode" :model-value="mode" :choices="CHOICES" :label="t('settings.intruder.label')" :disabled="saving" @update:model-value="save" />
    <span v-else class="phantom-skeleton p-settings-intruder__loading" aria-hidden="true" />
  </PSettingsCard>
</template>

<style scoped>
.p-settings-intruder__loading {
  height: 120px;
  border-radius: var(--r-3);
}
</style>
