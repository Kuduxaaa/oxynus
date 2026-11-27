/**
 * A window over a long list of fixed-height rows: only the rows in view
 * (plus a margin) are rendered. The scroll position and the viewport
 * height are read from the element itself on scroll and on resize, so
 * the window is right however the element came to be mounted.
 */

import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'

export interface WindowItem {
  index: number
  start: number
}

export function useRowWindow(element: Ref<HTMLElement | null>, count: () => number, rowHeight: number, overscan = 12) {
  const scrollTop = ref<number>(0)
  const height = ref<number>(0)

  let observer: ResizeObserver | null = null

  function read(): void {
    if (element.value) {
      scrollTop.value = element.value.scrollTop
      height.value = element.value.clientHeight
    }
  }

  watch(element, (current, previous) => {
    previous?.removeEventListener('scroll', read)
    observer?.disconnect()

    if (current) {
      current.addEventListener('scroll', read, { passive: true })
      observer = new ResizeObserver(read)
      observer.observe(current)
      read()
    }
  }, { immediate: true })

  onBeforeUnmount(() => {
    element.value?.removeEventListener('scroll', read)
    observer?.disconnect()
  })

  const total = computed<number>(() => count() * rowHeight)

  const items = computed<WindowItem[]>(() => {
    const first = Math.max(0, Math.floor(scrollTop.value / rowHeight) - overscan)
    const last = Math.min(count(), Math.ceil((scrollTop.value + height.value) / rowHeight) + overscan)
    const visible: WindowItem[] = []

    for (let index = first; index < last; index += 1) {
      visible.push({ index, start: index * rowHeight })
    }

    return visible
  })

  return { items, total }
}
