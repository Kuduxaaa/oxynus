<script setup lang="ts">
/**
 * A page's own list (scan history, workflows, notes, findings...), shown
 * as the last section of the channel list (`PChannelList`) below the
 * vault's modules, the way a channel category sits under a server's
 * other categories. The page keeps owning its content: it is rendered
 * here and teleported into the channel list, under the page's title
 * with an optional `action` slot (usually a "+" button) and footer text.
 * Up and Down move between its rows.
 */

import { ref } from 'vue'
import { useArrowNavigation } from '@/composables/useArrowNavigation'

interface Props {
  title:   string
  footer?: string
}

defineProps<Props>()

const root = ref<HTMLElement | null>(null)

useArrowNavigation(root, 'button.p-nav-row, button.p-proxy-nav__item')
</script>

<template>
  <Teleport defer to="#p-channel-page">
    <section ref="root" class="p-page-list" :aria-label="title">
      <header class="p-page-list__head">
        <span>{{ title }}</span>
        <slot name="action" />
      </header>

      <div class="p-page-list__body">
        <slot />
      </div>

      <footer v-if="footer" class="p-page-list__foot">{{ footer }}</footer>
    </section>
  </Teleport>
</template>

<style scoped>
.p-page-list {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.p-page-list__head {
  position: sticky;
  top: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 30px;
  padding: 0 8px;
  background: var(--bg-elev);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-page-list__body {
  min-height: 0;
}

.p-page-list__foot {
  margin-top: 8px;
  padding: 8px 8px 0;
  border-top: 1px solid var(--line-soft);
  font-size: var(--t-xs);
  color: var(--fg-faint);
}
</style>
