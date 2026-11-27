<script setup lang="ts">
/**
 * Panel for creating things (vaults, targets, scans, findings,
 * signatures), docked to the right edge of the window.
 *
 * It slides in over the workspace without darkening, blurring or locking
 * the page: the user can keep scrolling, reading scope or copying a URL
 * from the page while filling the form. It closes on Escape, the close
 * button or a footer action, never on a stray click elsewhere. The width
 * is dragged from its left edge and remembered.
 *
 * Two-way bound via `v-model:open`; the default slot is the body and the
 * `footer` slot gets a `close` function.
 */

import { toRef } from 'vue'
import { DialogClose, DialogContent, DialogDescription, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { useReturnFocus } from '@/composables/useReturnFocus'
import PIcon from '../atoms/PIcon.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import { useResizable } from '@/composables/useResizable'

interface Props {
  open:         boolean
  title:        string
  description?: string
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const panel = useResizable('composer', { initial: 460, min: 380, max: 760 })

const { restore } = useReturnFocus(toRef(props, 'open'))

function close(): void {
  emit('update:open', false)
}
</script>

<template>
  <DialogRoot :open="open" :modal="false" @update:open="(value: boolean) => emit('update:open', value)">
    <DialogPortal>
      <DialogContent
        class="p-composer"
        :class="{ 'is-dragging': panel.dragging.value }"
        :style="{ width: `${panel.width.value}px` }"
        @interact-outside.prevent
        @close-auto-focus="restore"
      >
        <PResizeHandle :panel="panel" edge="start" label="Resize panel" />

        <header class="p-composer__head">
          <div class="p-composer__head-text">
            <DialogTitle class="p-composer__title">{{ title }}</DialogTitle>

            <DialogDescription v-if="description" class="p-composer__description">
              {{ description }}
            </DialogDescription>
          </div>

          <DialogClose class="p-composer__close" aria-label="Close">
            <PIcon name="close" :size="15" />
          </DialogClose>
        </header>

        <div class="p-composer__body">
          <slot />
        </div>

        <footer v-if="$slots.footer" class="p-composer__footer">
          <span class="p-composer__hint"><kbd>Esc</kbd> close</span>

          <div class="p-composer__actions">
            <slot name="footer" :close="close" />
          </div>
        </footer>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.p-composer {
  position: fixed;
  top: 10px;
  right: 10px;
  bottom: 10px;
  z-index: 80;
  display: flex;
  flex-direction: column;
  max-width: calc(100vw - 96px);
  background: var(--floating);
  border-radius: var(--r-4);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.04),
    -24px 0 64px rgba(0, 0, 0, 0.55);
  outline: none;
  transition: width 320ms var(--ease-out);
}

.p-composer.is-dragging {
  transition: none;
}

.p-composer[data-state='open'] {
  animation: p-composer-in 340ms var(--ease-out);
}

.p-composer[data-state='closed'] {
  animation: p-composer-out 180ms var(--ease) forwards;
}

.p-composer__head {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 26px 22px 6px 28px;
}

.p-composer__head-text {
  flex: 1;
  min-width: 0;
}

.p-composer__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.015em;
  line-height: 1.2;
  color: var(--fg);
}

.p-composer__description {
  margin: 8px 0 0;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg-subtle);
  text-wrap: pretty;
}

.p-composer__close {
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-top: -4px;
  border-radius: var(--r-2);
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-composer__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-composer__body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 22px 28px 28px;
  overflow-y: auto;
}

.p-composer__footer {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px 16px 28px;
  border-top: 1px solid var(--line-soft);
}

.p-composer__hint {
  flex: 1;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-composer__hint kbd {
  font-family: var(--font-sans);
  font-size: 10.5px;
  padding: 1px 6px;
  margin-right: 4px;
  border-radius: 5px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--fg-subtle);
}

.p-composer__actions {
  display: flex;
  gap: 8px;
}

@keyframes p-composer-in {
  from {
    opacity: 0;
    transform: translateX(28px);
  }
}

@keyframes p-composer-out {
  to {
    opacity: 0;
    transform: translateX(20px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .p-composer[data-state='open'],
  .p-composer[data-state='closed'] {
    animation-duration: 1ms;
  }
}
</style>
