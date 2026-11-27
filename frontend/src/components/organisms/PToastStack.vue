<script setup lang="ts">
/**
 * Short confirmations and errors raised through the UI store, announced
 * politely to screen readers.
 */
import PIcon from '../atoms/PIcon.vue'
import { useUiStore } from '@/stores/ui'

const ui = useUiStore()
</script>

<template>
  <div class="p-toasts" role="status" aria-live="polite">
    <div v-for="toast in ui.toasts" :key="toast.id" class="p-toast" :class="`p-toast--${toast.tone}`">
      <span class="p-toast__text">{{ toast.text }}</span>
      <button type="button" class="p-toast__close" aria-label="Dismiss" @click="ui.dismiss(toast.id)">
        <PIcon name="close" :size="12" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.p-toasts {
  position: fixed;
  right: 16px;
  bottom: 16px;
  z-index: 900;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.p-toast {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 380px;
  padding: 8px 8px 8px 12px;
  font-size: var(--t-sm);
  color: var(--fg);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--r-2);
  box-shadow: var(--shadow-2);
}

.p-toast--danger {
  border-color: var(--sev-critical-bd);
  color: var(--sev-critical);
}

.p-toast__text {
  flex: 1;
}

.p-toast__close {
  display: inline-flex;
  padding: 4px;
  color: var(--fg-subtle);
  border-radius: var(--r-1);
}

.p-toast__close:hover {
  color: var(--fg);
  background: var(--hover);
}
</style>
