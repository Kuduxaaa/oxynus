<script setup lang="ts">
/**
 * What body downloads and exports contain. Saved on the backend as soon
 * as it changes; the backend applies it to every download.
 */

import { computed } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import type { ExportRedactionMode } from '@/api/types'
import { type MessageKey, t } from '@/i18n'
import { useRedactionStore } from '@/stores/redaction'

const CHOICES = computed<Choice<ExportRedactionMode>[]>(() => [
  { value: 'redact', title: t('settings.exports.redact'), text: t('settings.exports.redactText'), recommended: true },
  { value: 'ask',    title: t('settings.exports.ask'),    text: t('settings.exports.askText') },
  { value: 'reveal', title: t('settings.exports.reveal'), text: t('settings.exports.revealText'), caution: true },
])

const MESSAGES: Record<ExportRedactionMode, MessageKey> = {
  redact: 'settings.exports.savedRedact',
  ask:    'settings.exports.savedAsk',
  reveal: 'settings.exports.savedReveal',
}

const redaction = useRedactionStore()

const mode = computed<ExportRedactionMode>({
  get: () => redaction.policy?.export.mode ?? 'redact',
  set: (value) => {
    void redaction.save({ export: { mode: value } }, t(MESSAGES[value]))
  },
})
</script>

<template>
  <PSettingsCard icon="external" :title="t('settings.exports.title')" :text="t('settings.exports.text')">
    <PChoiceList v-model="mode" :choices="CHOICES" :label="t('settings.exports.label')" :disabled="redaction.saving" />
  </PSettingsCard>
</template>
