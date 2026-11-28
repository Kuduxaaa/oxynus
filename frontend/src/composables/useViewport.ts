/**
 * How much room the window has, shared by the shell. Below `tight` the
 * sidebar yields to the agent panel while it is open (see
 * `utils/shellLayout`); below `compact` the agent panel slides over the
 * page instead of narrowing it; below `narrow` the sidebar becomes a
 * drawer over the page too, so the page itself always keeps a usable
 * width.
 */

import { useMediaQuery } from '@vueuse/core'
import type { Ref } from 'vue'
import { SIDEBAR_YIELD_BELOW } from '@/utils/shellLayout'

export const COMPACT_BELOW = 1100

export const NARROW_BELOW = 900

interface Viewport {
  tight:   Ref<boolean>
  compact: Ref<boolean>
  narrow:  Ref<boolean>
}

let viewport: Viewport | null = null

/**
 * The shared breakpoints, created once.
 */
export function useViewport(): Viewport {
  viewport ??= {
    tight:   useMediaQuery(`(max-width: ${SIDEBAR_YIELD_BELOW - 0.02}px)`),
    compact: useMediaQuery(`(max-width: ${COMPACT_BELOW - 0.02}px)`),
    narrow:  useMediaQuery(`(max-width: ${NARROW_BELOW - 0.02}px)`),
  }

  return viewport
}
