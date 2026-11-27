<script setup lang="ts">
/**
 * Phantom's vermillion torii, the application logo.
 *
 * Treated as a logo, not decoration: it appears once, at the top of the
 * navigation rail, and never in icon positions.
 */

interface Props {
  size?: number
}

withDefaults(defineProps<Props>(), {
  size: 22,
})
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" role="img" aria-label="Phantom">
    <path d="M1.2 3.6c7.2 1.5 14.4 1.5 21.6 0l-.6 2.6c-6.8 1.3-13.6 1.3-20.4 0z" fill="var(--accent)" />
    <rect x="3.2" y="9.4" width="17.6" height="1.9" fill="var(--accent)" />
    <path d="M5.6 6.9h2.2l.3 15.1H5.2zM16.2 6.9h2.2l.4 15.1h-2.9z" fill="var(--accent)" />
  </svg>
</template>
