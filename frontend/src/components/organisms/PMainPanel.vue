<script setup lang="ts">
/**
 * The workspace sheet: the raised, rounded surface every page draws its
 * main content on, set apart from the navigation on the black ground.
 * It is the target of the shell's "Skip to content" link (`#main`).
 */
</script>

<template>
  <main id="main" class="p-sheet" tabindex="-1">
    <slot />
  </main>
</template>

<style scoped>
.p-sheet:focus {
  outline: none;
}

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
    0 24px 60px var(--shade-5);
  overflow: hidden;
  animation: p-sheet-in var(--dur-slow) var(--ease-out);
}

@media (max-width: 1366px) {
  .p-sheet {
    margin: 8px 8px 8px 0;
  }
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
