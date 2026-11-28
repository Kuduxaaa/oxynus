import { onMounted, ref } from 'vue'

import type { Ref } from 'vue'

/**
 * A flag that turns true one frame after mount, so bars and rings can
 * animate from empty to their value. Reduced motion is handled in CSS,
 * where the transition durations drop to zero.
 */
export function useReveal(): Ref<boolean> {
  const revealed = ref<boolean>(false)

  onMounted(() => {
    window.requestAnimationFrame(() => {
      revealed.value = true
    })
  })

  return revealed
}

/**
 * A share of a total as a CSS percentage.
 *
 * @param part  Part of the total.
 * @param total The total, may be zero.
 */
export function percent(part: number, total: number): string {
  return total > 0 ? `${(part / total) * 100}%` : '0%'
}
