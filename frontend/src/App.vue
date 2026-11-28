<script setup lang="ts">
/**
 * Application root. Mounts the app shell, or a standalone full-screen
 * route (the first-run onboarding) without it.
 */
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'

const route = useRoute()

const standalone = computed<boolean>(() => route.meta.standalone === true)
</script>

<template>
  <RouterView v-if="standalone" />
  <AppLayout v-else />
</template>
