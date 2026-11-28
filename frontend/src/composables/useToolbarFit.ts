/**
 * Whether a message viewer toolbar is compact: measured from the DOM,
 * decided by `fitToolbar` (`utils/viewer/fit`).
 *
 * While the full toolbar is shown, the width its row needs is the sum of
 * its items, the tools group counted item by item since that group may
 * itself wrap. When what the toolbar holds changes (another mode, fold
 * actions appearing), the full row is shown again and measured anew.
 */

import { nextTick, ref, watch, type Ref } from 'vue'
import { useElementSize } from '@vueuse/core'
import { FULL_TOOLBAR, fitToolbar, type ToolbarFit } from '@/utils/viewer/fit'

/**
 * The width of an item with its own margins.
 */
function outerWidth(item: HTMLElement): number {
  const style = getComputedStyle(item)

  return item.offsetWidth + (parseFloat(style.marginLeft) || 0) + (parseFloat(style.marginRight) || 0)
}

/**
 * The width a flex row needs to hold its items on one line.
 */
function naturalWidth(row: HTMLElement, group: string): number {
  const style = getComputedStyle(row)
  const items = [...row.children] as HTMLElement[]
  const gap = (parseFloat(style.columnGap) || 0) * Math.max(0, items.length - 1)

  const width = items.reduce((sum, item) => sum + (item.matches(group) ? naturalWidth(item, group) : outerWidth(item)), 0)

  return width + gap + (parseFloat(style.paddingLeft) || 0) + (parseFloat(style.paddingRight) || 0)
}

/**
 * Track whether the toolbar should be compact.
 *
 * Args:
 *     bar: The toolbar element.
 *     group: Selector of the tools group inside it.
 *     content: Getter of a key that changes whenever the items change.
 */
export function useToolbarFit(bar: Ref<HTMLElement | null>, group: string, content: () => string): Ref<boolean> {
  const { width } = useElementSize(bar, undefined, { box: 'border-box' })
  const state = ref<ToolbarFit>(FULL_TOOLBAR)
  const compact = ref(false)

  function update(): void {
    const natural = !state.value.compact && bar.value ? naturalWidth(bar.value, group) : null

    state.value = fitToolbar(state.value, width.value, natural)
    compact.value = state.value.compact
  }

  watch(width, () => void nextTick(update))

  watch(content, () => {
    state.value = FULL_TOOLBAR
    compact.value = false
    void nextTick(update)
  })

  return compact
}
