<script setup lang="ts">
/**
 * Panel for creating and managing things (vaults, targets, scans,
 * findings, reports, imports), docked to the right edge of the window.
 *
 * It is a roomy sheet, 60% of the window by default: a header with an
 * optional icon, title and description, a scrolling body and a footer
 * that always stays in view. It slides in from the right edge quickly
 * and the workspace behind it is dimmed and blurred. It closes on
 * Escape, the close button, a footer action or a click on the dimmed
 * backdrop (a press that starts on the backdrop, so a drag that ends
 * there does not count). The width is dragged from its left edge and
 * remembered per size.
 *
 * Sizes: `md` for forms, `lg` for pickers and documents.
 *
 * The body may use `.p-composer-section` (a titled group) and
 * `.p-composer-row` (fields side by side, stacked when the panel is
 * narrow) from `composer-content.css`.
 *
 * Two-way bound via `v-model:open`; the default slot is the body, the
 * `icon` slot replaces the icon (a picture, for instance), the `actions`
 * slot sits beside the close button and the `footer` slot gets a
 * `close` function.
 */

import { ref, toRef } from 'vue'
import { DialogClose, DialogContent, DialogDescription, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import type { IconName } from '../icons/icon-paths'
import { useReturnFocus } from '@/composables/useReturnFocus'
import { useResizable } from '@/composables/useResizable'
import PIcon from '../atoms/PIcon.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import { t } from '@/i18n'
import { Translation as I18nT } from 'vue-i18n'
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

const pressed = ref<boolean>(false)

function close(): void {
  emit('update:open', false)
}

/**
 * On open, focus the field marked `autofocus` (the browser ignores the
 * attribute on content inserted later), else the first field of the
 * body; a panel without fields takes focus itself, so the resize handle
 * or the close button never opens with a focus ring.
 */
function focusFirst(event: Event): void {
  const content = event.target as HTMLElement | null
  const field   = content?.querySelector<HTMLElement>('[autofocus]')
    ?? content?.querySelector<HTMLElement>('.p-composer__body :is(input, textarea, select, [contenteditable="true"]):not(:disabled)')

  const target  = field ?? content

  event.preventDefault()
  target?.focus()
}

/**
 * Close on a click whose press also began on the backdrop.
 */
function backdrop(): void {
  if (pressed.value) {
    close()
  }

  pressed.value = false
}
</script>

<template>
  <DialogRoot :open="open" :modal="false" @update:open="(value: boolean) => emit('update:open', value)">
    <DialogPortal>
      <Transition name="p-composer-shade">
        <div v-if="open" class="p-composer-shade" aria-hidden="true" @pointerdown.self="pressed = true" @click.self="backdrop" />
      </Transition>

      <DialogContent
        class="p-composer"
        :class="{ 'is-dragging': panel.dragging.value }"
        :style="{ width: `${panel.width.value}px` }"
        @interact-outside.prevent
        @open-auto-focus="focusFirst"
        @close-auto-focus="restore"
      >
        <header class="p-composer__head">
          <span v-if="$slots.icon" class="p-composer__icon is-custom" aria-hidden="true">
            <slot name="icon" />
          </span>

          <span v-else-if="icon" class="p-composer__icon" aria-hidden="true">
            <PIcon :name="icon" :size="18" />
          </span>

          <div class="p-composer__head-text">
            <DialogTitle class="p-composer__title">{{ title }}</DialogTitle>

            <DialogDescription v-if="description" class="p-composer__description">
              {{ description }}
            </DialogDescription>
          </div>

          <div v-if="$slots.actions" class="p-composer__head-actions">
            <slot name="actions" />
          </div>

          <DialogClose class="p-composer__close" :aria-label="t('shell.composer.close')">
            <PIcon name="close" :size="16" />
          </DialogClose>
        </header>

        <div class="p-composer__body">
          <slot />
        </div>

        <footer v-if="$slots.footer" class="p-composer__footer">
          <I18nT keypath="shell.composer.escape" tag="span" class="p-composer__hint" scope="global"><template #key><kbd>Esc</kbd></template></I18nT>

          <div class="p-composer__actions">
            <slot name="footer" :close="close" />
          </div>
        </footer>

        <PResizeHandle :panel="panel" edge="start" :label="t('shell.composer.resize')" />
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped src="./composer.css"></style>
