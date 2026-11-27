<script setup lang="ts">
/**
 * Panel for creating and managing things (vaults, targets, scans,
 * findings, reports, imports), docked to the right edge of the window.
 *
 * It is a roomy sheet, 60% of the window by default: a header with an
 * optional icon, title and description, a scrolling body and a footer
 * that always stays in view. The workspace behind it is dimmed and
 * blurred to keep attention on the panel, yet stays usable: the user can
 * keep scrolling or copy from it while filling the form. It closes on
 * Escape, the close button or a footer action, never on a stray click
 * elsewhere. The width is dragged from its left edge and remembered per
 * size.
 *
 * Sizes: `md` for forms, `lg` for pickers and documents.
 *
 * The body may use `.p-composer-section` (a titled group) and
 * `.p-composer-row` (fields side by side, stacked when the panel is
 * narrow) from `composer-content.css`.
 *
 * Two-way bound via `v-model:open`; the default slot is the body and the
 * `footer` slot gets a `close` function.
 */

import { toRef } from 'vue'
import { DialogClose, DialogContent, DialogDescription, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import type { IconName } from '../icons/icon-paths'
import { useReturnFocus } from '@/composables/useReturnFocus'
import { useResizable } from '@/composables/useResizable'
import PIcon from '../atoms/PIcon.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import './composer-content.css'

interface Props {
  open:         boolean
  title:        string
  description?: string
  icon?:        IconName
  size?:        'md' | 'lg'
}

const props = withDefaults(defineProps<Props>(), { description: undefined, icon: undefined, size: 'md' })

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const viewport = window.innerWidth

const SIZES = {
  md: { initial: Math.round(viewport * 0.6), min: 560, max: Math.max(560, viewport - 96) },
  lg: { initial: Math.round(viewport * 0.6), min: 720, max: Math.max(720, viewport - 96) },
}

const panel = useResizable(`composer-wide-${props.size}`, SIZES[props.size])

const { restore } = useReturnFocus(toRef(props, 'open'))

function close(): void {
  emit('update:open', false)
}
</script>

<template>
  <DialogRoot :open="open" :modal="false" @update:open="(value: boolean) => emit('update:open', value)">
    <DialogPortal>
      <Transition name="p-composer-shade">
        <div v-if="open" class="p-composer-shade" aria-hidden="true" />
      </Transition>

      <DialogContent
        class="p-composer"
        :class="{ 'is-dragging': panel.dragging.value }"
        :style="{ width: `${panel.width.value}px` }"
        @interact-outside.prevent
        @close-auto-focus="restore"
      >
        <PResizeHandle :panel="panel" edge="start" label="Resize panel" />

        <header class="p-composer__head">
          <span v-if="icon" class="p-composer__icon" aria-hidden="true">
            <PIcon :name="icon" :size="18" />
          </span>

          <div class="p-composer__head-text">
            <DialogTitle class="p-composer__title">{{ title }}</DialogTitle>

            <DialogDescription v-if="description" class="p-composer__description">
              {{ description }}
            </DialogDescription>
          </div>

          <DialogClose class="p-composer__close" aria-label="Close">
            <PIcon name="close" :size="16" />
          </DialogClose>
        </header>

        <div class="p-composer__body">
          <slot />
        </div>

        <footer v-if="$slots.footer" class="p-composer__footer">
          <span class="p-composer__hint"><kbd>Esc</kbd> to close</span>

          <div class="p-composer__actions">
            <slot name="footer" :close="close" />
          </div>
        </footer>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped src="./composer.css"></style>
