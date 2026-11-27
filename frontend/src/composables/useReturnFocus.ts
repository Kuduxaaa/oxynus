/**
 * Return focus to whatever opened a panel when it closes.
 *
 * Docked panels and the command palette open from shortcuts and store
 * actions rather than a trigger element, so the browser would otherwise
 * drop focus on the page body. The element focused when `open` became
 * true is remembered and focused again on close, if it is still in the
 * document.
 */

import { watch, type Ref } from 'vue'

export function useReturnFocus(open: Ref<boolean>): { restore: (event?: Event) => void } {
  let previous: HTMLElement | null = null

  watch(open, (value, before) => {
    if (value && !before) {
      previous = document.activeElement instanceof HTMLElement ? document.activeElement : null
    }
  }, { immediate: true })

  function restore(event?: Event): void {
    if (previous && previous.isConnected) {
      event?.preventDefault()
      previous.focus()
    }

    previous = null
  }

  return { restore }
}
