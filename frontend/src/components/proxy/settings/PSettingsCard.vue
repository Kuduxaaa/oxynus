<script setup lang="ts">
/**
 * One card of the proxy settings page: an icon, a title and a short
 * description on top, the card's content in the default slot below.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { IconName } from '@/components/icons/icon-paths'

interface Props {
  icon:  IconName
  title: string
  text:  string
}

defineProps<Props>()
</script>

<template>
  <section class="p-settings-card">
    <header class="p-settings-card__head">
      <span class="p-settings-card__icon"><PIcon :name="icon" :size="16" /></span>
      <div>
        <h2>{{ title }}</h2>
        <p>{{ text }}</p>
      </div>
    </header>

    <slot />
  </section>
</template>

<style scoped>
.p-settings-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px 22px 22px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 var(--sheen);
}

.p-settings-card__head {
  display: flex;
  gap: 14px;
}

.p-settings-card__icon {
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-3);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-muted);
}

.p-settings-card__head h2 {
  margin: 2px 0 0;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
}

.p-settings-card__head p {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg-subtle);
  text-wrap: pretty;
}

@media (max-width: 639.98px) {
  .p-settings-card {
    padding: 16px 14px 18px;
  }

  .p-settings-card__icon {
    display: none;
  }
}
</style>
