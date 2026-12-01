/**
 * How much room the window has, shared by the shell: below `compact`
 * the agent panel slides over the page instead of narrowing it, so the
 * page keeps a usable width beside the vault column and channel list.
 */

import { useMediaQuery } from '@vueuse/core'
import type { Ref } from 'vue'

export const COMPACT_BELOW = 1100

interface Viewport {
  compact: Ref<boolean>
}

let viewport: Viewport | null = null

/**
 * The shared breakpoints, created once.
 */
export function useViewport(): Viewport {
  viewport ??= {
    compact: useMediaQuery(`(max-width: ${COMPACT_BELOW - 0.02}px)`),
  }

  return viewport
}
