<script setup lang="ts">
/**
 * Placeholder for routes whose feature is not built yet (Workflows, Notes).
 *
 * States plainly what the feature will do instead of offering buttons that
 * pretend to work. The features are tracked in ROADMAP.md.
 */
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'

interface Props {
  title: string
  hint: string
}

defineProps<Props>()
</script>

<template>
  <PMainPanel>
    <PEmptyTorii as="h1" :title="title" :hint="hint" />
  </PMainPanel>
</template>
