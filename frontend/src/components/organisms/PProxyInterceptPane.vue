<script setup lang="ts">
/**
 * Proxy "Intercept" sub-pane.
 *
 * Holding requests to edit, forward or drop them is not built yet, so this
 * pane only says so and points at what works today.
 */

import PEmptyTorii from '../atoms/PEmptyTorii.vue'
</script>

<template>
  <div class="p-proxy-intercept__empty">
    <PEmptyTorii
      title="Intercept is not available yet"
      hint="Holding requests so you can edit, forward or drop them is planned. Until then, captured traffic lands in History and any request can be edited and resent from Repeater."
    />
  </div>
</template>

<style scoped>
.p-proxy-intercept__empty {
  padding: 40px;
  flex: 1;
  display: flex;
}
</style>
