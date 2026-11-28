<script setup lang="ts">
/**
 * A labelled on/off chip for what an agent may do in this window (share
 * the view, navigate): the word says what it controls, the state reads
 * from its surface (raised when on, hollow when off, amber when a
 * paused state needs attention). A switch to assistive technology; the
 * title explains the current state in a sentence.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { IconName } from '@/components/icons/icon-paths'

interface Props {
  on:        boolean
  label:     string
  icon:      IconName
  hint:      string
  warn?:     boolean
  disabled?: boolean
}

withDefaults(defineProps<Props>(), {
  warn:     false,
  disabled: false,
})

const emit = defineEmits<{ toggle: [value: boolean] }>()
</script>

<template>
  <button
    type="button"
    role="switch"
    class="p-access"
    :class="{ 'is-on': on, 'is-warn': warn && !on }"
    :aria-checked="on"
    :aria-label="label"
    :title="hint"
    :disabled="disabled"
    @click="emit('toggle', !on)"
  >
    <PIcon :name="icon" :size="12" />
    <span>{{ label }}</span>
  </button>
</template>

<style scoped>
.p-access {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex-shrink: 0;
  height: 22px;
  padding: 0 8px 0 7px;
  border-radius: var(--r-1);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 11.5px;
  font-weight: 500;
  color: var(--fg-faint);
  white-space: nowrap;
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-access:hover:not(:disabled) {
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-access.is-on {
  background: var(--surface-3);
  color: var(--fg-muted);
}

.p-access.is-warn {
  color: var(--warn);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--warn) 35%, transparent);
}

.p-access:disabled {
  cursor: default;
  opacity: 0.6;
}

.p-access:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}
</style>
