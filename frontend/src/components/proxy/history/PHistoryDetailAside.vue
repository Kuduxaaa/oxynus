<script setup lang="ts">
/**
 * The resizable request panel beside the history table: slides in when a
 * request is open, resizes from its left edge (width remembered), and
 * closes with its close button. Holds the request detail.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import PResizeHandle from '@/components/atoms/PResizeHandle.vue'
import PProxyDetail from './PProxyDetail.vue'
import { useResizable } from '@/composables/useResizable'
import { useProxyStore } from '@/stores/proxy'
import type { ProxyEntry } from '@/types'

interface Props {
  request:   ProxyEntry | undefined
  noteFocus: number
}

defineProps<Props>()

const emit = defineEmits<{ repeat: [send: boolean] }>()

const tagsOpen = defineModel<boolean>('tagsOpen', { default: false })

const proxy = useProxyStore()

const panel = useResizable('proxy-detail', { initial: 520, min: 360, max: 960 })
</script>

<template>
  <Transition name="p-aside">
    <aside
      v-if="request"
      class="p-aside"
      :class="{ 'is-dragging': panel.dragging.value }"
      :style="{ width: `${panel.width.value}px` }"
    >
      <PResizeHandle :panel="panel" edge="start" label="Resize request panel" />

      <button type="button" class="p-aside__close" aria-label="Close request panel" @click="proxy.clearSelection()">
        <PIcon name="close" :size="14" />
      </button>

      <PProxyDetail
        v-model:tags-open="tagsOpen"
        :request="request"
        :note-focus="noteFocus"
        @repeat="(send: boolean) => emit('repeat', send)"
      />
    </aside>
  </Transition>
</template>

<style scoped>
.p-aside {
  position: relative;
  flex-shrink: 0;
  display: flex;
  min-height: 0;
  border-left: 1px solid var(--line);
  transition: width 320ms var(--ease-out);
}

.p-aside.is-dragging {
  transition: none;
}

.p-aside__close {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
}

.p-aside__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-aside-enter-active {
  transition:
    opacity 220ms var(--ease-out),
    transform 280ms var(--ease-out);
}

.p-aside-leave-active {
  transition:
    opacity 140ms var(--ease),
    transform 140ms var(--ease);
}

.p-aside-enter-from,
.p-aside-leave-to {
  opacity: 0;
  transform: translateX(16px);
}

@media (max-width: 899.98px) {
  .p-aside {
    position: fixed;
    inset: 0 0 0 auto;
    z-index: 46;
    width: min(560px, 100vw) !important;
    border-left: 0;
    background: var(--surface);
    box-shadow: -24px 0 80px var(--shade-6);
  }

  .p-aside > .p-resize-handle {
    display: none;
  }
}
</style>
