<script setup lang="ts">
/**
 * The Appearance section of Settings: interface preferences kept on this
 * device. Theme comes first; Language takes the card below it, and a
 * first-run onboarding can reuse the same cards.
 */

import PSettingsLanguage from './PSettingsLanguage.vue'
import PSettingsTheme from './PSettingsTheme.vue'
</script>

<template>
  <div class="p-settings-appearance">
    <PSettingsTheme />
    <PSettingsLanguage />
  </div>
</template>

<style scoped>
.p-settings-appearance {
  display: grid;
  gap: 16px;
}
</style>
