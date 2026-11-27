<script setup lang="ts">
/**
 * The workspace sheet: the raised, rounded surface every page draws its
 * main content on, set apart from the navigation on the black ground.
 */
</script>

<template>
  <main class="p-sheet">
    <slot />
  </main>
</template>

<style scoped>
.p-sheet {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  margin: 10px 10px 10px 0;
  border-radius: var(--r-4);
  background: var(--surface);
  box-shadow:
    0 0 0 1px var(--edge),
    0 24px 60px rgba(0, 0, 0, 0.5);
  overflow: hidden;
  animation: p-sheet-in var(--dur-slow) var(--ease-out);
}

@keyframes p-sheet-in {
  from {
    opacity: 0;
    transform: translateY(4px);
  }

  to {
    opacity: 1;
    transform: none;
  }
}
</style>
