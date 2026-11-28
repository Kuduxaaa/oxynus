/**
 * Size and collapsed state of a resizable panel.
 *
 * The values are interface preferences, so they are remembered in
 * localStorage under `phantom.panel.<key>`; nothing else is stored there.
 *
 * While dragging, the panel follows the pointer past its limits with some
 * resistance instead of stopping hard, and a collapsible panel fades out as
 * it narrows. Nothing is decided until the pointer is released: then the
 * panel either collapses or settles back inside its limits, animated.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, ref, type ComputedRef, type Ref } from 'vue'

export interface ResizableOptions {
  initial:      number
  min:          number
  max:          number
  collapsible?: boolean
  collapsed?:   boolean
}

export interface Resizable {
  size:      ComputedRef<number>
  width:     ComputedRef<number>
  presence:  ComputedRef<number>
  collapsed: ComputedRef<boolean>
  dragging:  Ref<boolean>
  min:       number
  max:       number
  initial:   number
  drag:      (value: number) => void
  release:   () => void
  setSize:   (value: number) => void
  toggle:    () => void
  reset:     () => void
}

interface PanelPreference {
  size:      number
  collapsed: boolean
}

const RESISTANCE = 0.35
const COLLAPSE_AT = 0.7

/**
 * Create the state for one panel.
 *
 * Args:
 *     key: Stable name of the panel, used for the storage key.
 *     options: Initial, minimum and maximum width in pixels, and whether
 *         the panel can be collapsed by dragging it narrow.
 */
export function useResizable(key: string, options: ResizableOptions): Resizable {
  const stored = useLocalStorage<PanelPreference>(
    `phantom.panel.${key}`,
    { size: options.initial, collapsed: Boolean(options.collapsed) },
    { mergeDefaults: true },
  )

  const dragging = ref(false)
  const preview = ref<number | null>(null)

  const clamp = (value: number): number => Math.min(options.max, Math.max(options.min, Math.round(value)))

  const size = computed(() => clamp(stored.value.size))
  const collapsed = computed(() => Boolean(options.collapsible && stored.value.collapsed))

  const width = computed<number>(() => {
    if (preview.value !== null) {
      return preview.value
    }

    return collapsed.value ? 0 : size.value
  })

  const presence = computed<number>(() => {
    if (!options.collapsible) {
      return 1
    }

    const floor = options.min * 0.45

    return Math.min(1, Math.max(0, (width.value - floor) / (options.min - floor)))
  })

  /**
   * Follow the pointer. Inside the limits the width is exact; past them it
   * keeps moving with resistance, all the way to zero for a collapsible
   * panel, so the user sees what releasing will do.
   */
  function drag(value: number): void {
    if (value > options.max) {
      preview.value = options.max + (value - options.max) * RESISTANCE * 0.4
    } else if (value < options.min) {
      const resisted = options.min - (options.min - value) * (options.collapsible ? 1 : RESISTANCE * 0.4)

      preview.value = Math.max(0, resisted)
    } else {
      preview.value = value
    }
  }

  /**
   * End a drag: collapse if the panel was pulled well below its minimum,
   * otherwise keep the width, snapped back inside the limits.
   */
  function release(): void {
    const value = preview.value

    preview.value = null

    if (value === null) {
      return
    }

    if (options.collapsible && value < options.min * COLLAPSE_AT) {
      stored.value = { ...stored.value, collapsed: true }

      return
    }

    stored.value = { size: clamp(value), collapsed: false }
  }

  function setSize(value: number): void {
    stored.value = { size: clamp(value), collapsed: false }
  }

  function toggle(): void {
    stored.value = { ...stored.value, collapsed: !stored.value.collapsed }
  }

  function reset(): void {
    stored.value = { size: options.initial, collapsed: false }
  }

  return {
    size,
    width,
    presence,
    collapsed,
    dragging,
    min: options.min,
    max: options.max,
    initial: options.initial,
    drag,
    release,
    setSize,
    toggle,
    reset,
  }
}
