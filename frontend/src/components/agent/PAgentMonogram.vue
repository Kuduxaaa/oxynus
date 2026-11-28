<script setup lang="ts">
/**
 * An agent's identity: a small monogram tile of its name (never a brand
 * logo) with a status dot from real activity.
 */

import { computed } from 'vue'

interface Props {
  name:    string
  status?: string | null
  size?:   number
}

const props = withDefaults(defineProps<Props>(), {
  status: null,
  size:   22,
})

const initial = computed<string>(() => props.name.trim().charAt(0).toUpperCase() || '?')
const tone = computed<string>(() => (['connected'].includes(props.status ?? '') ? 'is-on' : ['connecting', 'degraded'].includes(props.status ?? '') ? 'is-warn' : 'is-off'))
</script>

<template>
  <span class="p-mono" :style="{ width: `${size}px`, height: `${size}px`, fontSize: `${Math.round(size * 0.5)}px` }" aria-hidden="true">
    {{ initial }}
    <span v-if="status" class="p-mono__dot" :class="tone" />
  </span>
</template>

<style scoped>
.p-mono {
  position: relative;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-family: var(--font-display);
  font-weight: 700;
  color: var(--fg);
}

.p-mono__dot {
  position: absolute;
  right: -2px;
  bottom: -2px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px var(--surface);
  background: var(--fg-faint);
}

.p-mono__dot.is-on {
  background: var(--ok);
}

.p-mono__dot.is-warn {
  background: var(--warn);
}
</style>
