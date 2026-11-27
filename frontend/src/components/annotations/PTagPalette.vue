<script setup lang="ts">
/**
 * The fixed tag palette as a row of swatches; the current colour is
 * ringed. Emits the chosen colour.
 */

import type { TagColor } from '@/api/annotationTypes'
import { TAG_COLORS } from '@/utils/tagColors'

interface Props {
  current: TagColor
  label:   string
}

defineProps<Props>()

const emit = defineEmits<{ pick: [color: TagColor] }>()
</script>

<template>
  <div class="p-tag-palette" role="radiogroup" :aria-label="label">
    <button
      v-for="color in TAG_COLORS"
      :key="color.value"
      type="button"
      role="radio"
      :aria-checked="color.value === current"
      :title="color.label"
      :class="{ 'is-on': color.value === current }"
      :style="{ background: color.hex }"
      @click="emit('pick', color.value)"
    />
  </div>
</template>

<style scoped>
.p-tag-palette {
  display: flex;
  gap: 6px;
}

.p-tag-palette button {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  transition:
    transform var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease);
  position: relative;
}

.p-tag-palette button::after {
  content: '';
  position: absolute;
  inset: -3px -3px;
}

.p-tag-palette button:hover {
  transform: scale(1.12);
}

.p-tag-palette button.is-on {
  box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--fg-muted);
}
</style>
