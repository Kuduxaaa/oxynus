<script setup lang="ts">
/**
 * What body downloads and exports contain. Saved on the backend as soon
 * as it changes; the backend applies it to every download.
 */

import { computed } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import type { ExportRedactionMode } from '@/api/types'
import { useRedactionStore } from '@/stores/redaction'

const TEXT = 'Files leave the workstation: attached to reports, shared with a team, uploaded. Decide whether captured credentials go with them.'

const CHOICES: Choice<ExportRedactionMode>[] = [
  { value: 'redact', title: 'Mask secrets', text: 'Downloads always have credentials masked. Compressed bodies are saved decoded so they can be masked.', recommended: true },
  { value: 'ask', title: 'Ask every time', text: 'Each download offers a masked copy or the bytes as captured.' },
  { value: 'reveal', title: 'As captured', text: 'Downloads are the stored bytes, credentials included. A masked copy is still offered.', caution: true },
]

const MESSAGES: Record<ExportRedactionMode, string> = {
  redact: 'Downloads now mask secrets',
  ask:    'Downloads now ask each time',
  reveal: 'Downloads now keep captured secrets',
}

const redaction = useRedactionStore()

const mode = computed<ExportRedactionMode>({
  get: () => redaction.policy?.export.mode ?? 'redact',
  set: (value) => {
    void redaction.save({ export: { mode: value } }, MESSAGES[value])
  },
})
</script>

<template>
  <PSettingsCard icon="external" title="Downloads and exports" :text="TEXT">
    <PChoiceList v-model="mode" :choices="CHOICES" label="What downloads contain" :disabled="redaction.saving" />
  </PSettingsCard>
</template>
