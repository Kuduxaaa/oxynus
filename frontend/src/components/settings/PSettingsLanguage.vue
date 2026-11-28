<script setup lang="ts">
/**
 * The Language card of Settings → Appearance: the interface language,
 * each option named in its own language. Switches at once without a
 * reload and is remembered on this device (`useLocale`).
 */

import { computed } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import { useLocale } from '@/composables/useLocale'
import { type Locale, t } from '@/i18n'
import { useUiStore } from '@/stores/ui'

const ui = useUiStore()
const { locale, options } = useLocale()

const choices = computed<Choice<Locale>[]>(() => options.map((option) => ({
  value: option.value,
  title: option.label,
  text:  t(`settings.language.${option.value}`),
})))

const chosen = computed<Locale>({
  get: () => locale.value,
  set: (value) => {
    locale.value = value
    ui.notify(t('settings.language.changed'))
  },
})
</script>

<template>
  <PSettingsCard icon="globe" :title="t('settings.language.title')" :text="t('settings.language.text')">
    <PChoiceList v-model="chosen" :choices="choices" :label="t('settings.language.label')" />
  </PSettingsCard>
</template>
