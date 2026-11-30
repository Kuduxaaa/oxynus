<script setup lang="ts">
/**
 * Multi-line text input — two-way bound, optionally mono.
 */

import { useFieldLabel } from '@/composables/useFieldLabel'

interface Props {
  modelValue: string
  placeholder?: string
  rows?: number
  mono?: boolean
  disabled?: boolean
}

withDefaults(defineProps<Props>(), {
  rows: 4,
  mono: false,
})

defineEmits<{ 'update:modelValue': [value: string] }>()

const fieldLabel = useFieldLabel()
</script>

<template>
  <textarea
    :aria-labelledby="$attrs['aria-label'] || $attrs['aria-labelledby'] || false ? undefined : fieldLabel"
    :value="modelValue"
    :placeholder="placeholder"
    :rows="rows"
    :disabled="disabled"
    class="p-textarea"
    :class="{ 'is-mono': mono }"
    @input="$emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
  />
</template>

<style scoped>
.p-textarea {
  width: 100%;
  resize: vertical;
  min-height: 60px;
  background: var(--bg-sunken);
  color: var(--fg);
  border: 1px solid transparent;
  box-shadow: inset 0 0 0 1px var(--line);
  border-radius: var(--r-3);
  padding: 10px 12px;
  font-size: var(--t-md);
  line-height: 1.55;
  outline: none;
  transition:
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-textarea.is-mono {
  font-family: var(--font-mono);
  font-size: var(--t-sm);
  line-height: 1.7;
}

.p-textarea::placeholder {
  color: var(--fg-faint);
}

.p-textarea:hover {
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-textarea:focus {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-textarea:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
