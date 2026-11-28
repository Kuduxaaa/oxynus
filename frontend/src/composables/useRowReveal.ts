/**
 * Keep the selected row of a virtualized table in view.
 *
 * Rows have a fixed height and sit in a body under a sticky header, so
 * a row's position is known without rendering it. The row is scrolled
 * into view when the selection changes (after the DOM update, so a
 * detail that opened and shrank the table in the same render is already
 * accounted for), and again when the table is resized (a divider drag,
 * a layout switch) if the row was in view before. A row the user
 * scrolled away from is left alone.
 */

import { useResizeObserver } from '@vueuse/core'
import { watch, type Ref } from 'vue'

export interface RowRevealOptions {
  scroller:  Ref<HTMLElement | null>
  body:      Ref<HTMLElement | null>
  rowHeight: number
  bodyGap:   number
  selected:  () => number | null
  indexOf:   (id: number) => number
}

/**
 * Bind the reveal behaviour to a table whose selected row id is
 * `selected()`; returns `reveal(index)` for direct use.
 */
export function useRowReveal(options: RowRevealOptions): { reveal: (index: number) => void } {
  let lastHeight = 0

  function bounds(index: number): { top: number, bottom: number, head: number } {
    const offset = options.body.value?.offsetTop ?? 0
    const top = offset + index * options.rowHeight

    return { top, bottom: top + options.rowHeight, head: Math.max(0, offset - options.bodyGap) }
  }

  function visible(index: number, height: number): boolean {
    const element = options.scroller.value

    if (!element) {
      return false
    }

    const { top, bottom, head } = bounds(index)

    return top - head >= element.scrollTop && bottom <= element.scrollTop + height
  }

  function reveal(index: number): void {
    const element = options.scroller.value

    if (!element || index < 0) {
      return
    }

    const { top, bottom, head } = bounds(index)

    if (top - head < element.scrollTop) {
      element.scrollTop = top - head
    } else if (bottom > element.scrollTop + element.clientHeight) {
      element.scrollTop = bottom - element.clientHeight
    }
  }

  function selectedIndex(): number {
    const id = options.selected()

    return id === null ? -1 : options.indexOf(id)
  }

  watch(options.selected, () => reveal(selectedIndex()), { flush: 'post' })

  useResizeObserver(options.scroller, () => {
    const element = options.scroller.value

    if (!element) {
      return
    }

    const index = selectedIndex()

    if (index >= 0 && lastHeight > 0 && element.clientHeight !== lastHeight && visible(index, lastHeight)) {
      reveal(index)
    }

    lastHeight = element.clientHeight
  })

  return { reveal }
}
