/**
 * `v-overflow-title`: shows an element's full text as a native tooltip,
 * but only while that text is actually cut off by an ellipsis or a line
 * clamp. The check runs when the pointer enters, so rows that fit never
 * grow a redundant tooltip and a resized column is measured afresh.
 *
 * The bound value, when given, is the tooltip text; otherwise the
 * element's own text is used.
 */

import type { Directive } from 'vue'

const texts = new WeakMap<HTMLElement, string | undefined>()

/**
 * Sets or clears the title of `el` according to whether it overflows.
 */
function refresh(this: HTMLElement): void {
  const clipped = this.scrollWidth > this.clientWidth + 1 || this.scrollHeight > this.clientHeight + 1
  const text    = texts.get(this) ?? this.textContent?.trim() ?? ''

  if (clipped && text) {
    this.title = text
  } else {
    this.removeAttribute('title')
  }
}

export const vOverflowTitle: Directive<HTMLElement, string | undefined> = {
  mounted(el, binding) {
    texts.set(el, binding.value)
    el.addEventListener('pointerenter', refresh)
  },

  updated(el, binding) {
    texts.set(el, binding.value)
  },

  beforeUnmount(el) {
    el.removeEventListener('pointerenter', refresh)
    texts.delete(el)
  },
}
