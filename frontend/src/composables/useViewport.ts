/**
 * How much room the window has, shared by the shell and the pages.
 *
 * Below `compact` the agent panel slides over the page instead of
 * narrowing it. Below `narrow` the vault column and channel list leave
 * the row and open as one drawer from the page's top bar, so the page
 * has the whole width. Below `phone` the pages stack their own panes
 * (list over detail) instead of setting them side by side.
 */

import { useMediaQuery } from '@vueuse/core'
import type { Ref } from 'vue'

export const COMPACT_BELOW = 1100
export const NARROW_BELOW = 900
export const PHONE_BELOW = 640

interface Viewport {
  compact: Ref<boolean>
  narrow:  Ref<boolean>
  phone:   Ref<boolean>
}

let viewport: Viewport | null = null

/**
 * The shared breakpoints, created once.
 */
export function useViewport(): Viewport {
  viewport ??= {
    compact: useMediaQuery(`(max-width: ${COMPACT_BELOW - 0.02}px)`),
    narrow:  useMediaQuery(`(max-width: ${NARROW_BELOW - 0.02}px)`),
    phone:   useMediaQuery(`(max-width: ${PHONE_BELOW - 0.02}px)`),
  }

  return viewport
}
