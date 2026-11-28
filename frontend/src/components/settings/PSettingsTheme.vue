<script setup lang="ts">
/**
 * The Theme card of Settings → Appearance: Dark, Light or System
 * (`PThemeChoices`, shared with the onboarding). Applies at once and is
 * remembered on this device.
 */

import PThemeChoices from '@/components/molecules/PThemeChoices.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import { t } from '@/i18n'
</script>

<template>
  <PSettingsCard icon="sun" :title="t('settings.theme.title')" :text="t('settings.theme.text')">
    <PThemeChoices :label="t('settings.theme.title')" />
  </PSettingsCard>
</template>
