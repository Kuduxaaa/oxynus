<script setup lang="ts">
/**
 * A program's picture as a small rounded square, loaded lazily from
 * Phantom; the program's initials stand in when it has none or the
 * picture cannot be loaded.
 */

import { computed, ref, watch } from 'vue'
import { programPictureUrl } from '@/utils/programPicture'
import { initials } from '@/utils/vaultAvatar'

interface Props {
  program: { id: number; name: string; has_picture?: boolean }
  size?:   number
  radius?: number
}

const props = withDefaults(defineProps<Props>(), { size: 24, radius: 6 })

const failed = ref<boolean>(false)

watch(() => props.program.id, () => {
  failed.value = false
})

const url = computed<string | null>(() => (failed.value ? null : programPictureUrl(props.program)))
</script>

<template>
  <span class="p-program-picture" :style="{ width: `${size}px`, height: `${size}px`, borderRadius: `${radius}px`, fontSize: `${Math.round(size * 0.4)}px` }" aria-hidden="true">
    <img v-if="url" :src="url" alt="" loading="lazy" decoding="async" @error="failed = true" />
    <template v-else>{{ initials(program.name) }}</template>
  </span>
</template>

<style scoped>
.p-program-picture {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border-radius: 6px;
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--fg-subtle);
}

.p-program-picture img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
