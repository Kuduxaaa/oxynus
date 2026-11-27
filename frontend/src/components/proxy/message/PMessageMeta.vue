<script setup lang="ts">
/**
 * Body metadata under the viewer toolbar: content type, size, the
 * decoding pipeline and flags (truncated, binary), plus image dimensions
 * once the preview has loaded them.
 */

import type { BodyMeta } from '@/utils/viewer/bodyMeta'

interface Props {
  meta:        BodyMeta
  dimensions?: string | null
}

withDefaults(defineProps<Props>(), {
  dimensions: null,
})
</script>

<template>
  <div class="p-meta" aria-label="Body details">
    <span class="p-meta__type">{{ meta.contentType }}</span>
    <span>{{ meta.size }}</span>
    <span v-if="dimensions">{{ dimensions }}</span>
    <span v-if="meta.pipeline" class="p-meta__pipeline">{{ meta.pipeline }}</span>
    <span v-for="flag in meta.flags" :key="flag" class="p-meta__flag">{{ flag }}</span>
  </div>
</template>

<style scoped>
.p-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  padding: 4px 14px 6px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}

.p-meta__type {
  color: var(--fg-subtle);
}

.p-meta__pipeline {
  color: var(--fg-subtle);
}

.p-meta__flag {
  padding: 0 6px;
  border-radius: 4px;
  color: var(--sev-medium);
  background: color-mix(in srgb, var(--sev-medium) 10%, transparent);
}
</style>
