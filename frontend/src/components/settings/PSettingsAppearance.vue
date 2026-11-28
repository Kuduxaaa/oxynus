<script setup lang="ts">
/**
 * The Appearance section of Settings: interface preferences kept on this
 * device. Theme comes first, Language takes the card below it (the
 * onboarding reuses both controls), and the last card runs the
 * first-run setup again.
 */

import PSettingsLanguage from './PSettingsLanguage.vue'
import PSettingsSetup from './PSettingsSetup.vue'
import PSettingsTheme from './PSettingsTheme.vue'
</script>

<template>
  <div class="p-settings-appearance">
    <PSettingsTheme />
    <PSettingsLanguage />
    <PSettingsSetup />
  </div>
</template>

<style scoped>
.p-settings-appearance {
  display: grid;
  gap: 16px;
}
</style>
