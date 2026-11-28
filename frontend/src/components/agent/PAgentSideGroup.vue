<script setup lang="ts">
/**
 * A collapsible group of the Agent sidebar (Pinned, Recent, Archived,
 * Agents): a quiet heading that folds its rows, with an optional count,
 * and `aria-expanded` for assistive technology.
 */

import PIcon from '@/components/atoms/PIcon.vue'

interface Props {
  title:  string
  count?: number | null
}

withDefaults(defineProps<Props>(), {
  count: null,
})

const open = defineModel<boolean>('open', { default: true })
</script>

<template>
  <section class="p-side-group" :aria-label="title">
    <button type="button" class="p-side-group__head" :aria-expanded="open" @click="open = !open">
      <span>{{ title }}</span>
      <span v-if="count !== null" class="p-side-group__count">{{ count }}</span>
      <PIcon name="chevron-right" :size="11" class="p-side-group__chevron" :class="{ 'is-open': open }" />
    </button>

    <div v-if="open" class="p-side-group__rows">
      <slot />
    </div>
  </section>
</template>
