/**
 * State of the proxy timeline: the zoomed window, the brushed selection,
 * the buckets drawn for the window, and the figures and hosts for the
 * focused range (the selection, or the window when nothing is selected).
 */

import { computed, ref, watch, type ComputedRef, type Ref } from 'vue'
import type { ProxyEntry } from '@/types'
import {
  bucketize,
  timelineExtent,
  timelineHosts,
  timelineStats,
  type TimelineBucket,
  type TimelineHost,
  type TimelineRange,
  type TimelineStat,
} from '@/utils/timeline'

export interface Timeline {
  view:            Ref<TimelineRange | null>
  selection:       Ref<TimelineRange | null>
  extent:          ComputedRef<TimelineRange>
  windowRange:     ComputedRef<TimelineRange>
  focus:           ComputedRef<TimelineRange>
  buckets:         ComputedRef<TimelineBucket[]>
  stats:           ComputedRef<TimelineStat[]>
  hosts:           ComputedRef<TimelineHost[]>
  zoomToSelection: () => void
  resetView:       () => void
}

/**
 * Timeline state over the given entries. Clearing the history drops the
 * zoom and the selection.
 */
export function useTimeline(entries: () => ProxyEntry[]): Timeline {
  const view = ref<TimelineRange | null>(null)
  const selection = ref<TimelineRange | null>(null)

  const extent = computed<TimelineRange>(() => timelineExtent(entries()))

  const windowRange = computed<TimelineRange>(() => view.value ?? extent.value)

  const focus = computed<TimelineRange>(() => selection.value ?? windowRange.value)

  const buckets = computed<TimelineBucket[]>(() => bucketize(entries(), windowRange.value))

  const inFocus = computed<ProxyEntry[]>(() => entries().filter((entry) => entry.ts >= focus.value.start && entry.ts <= focus.value.end))

  const stats = computed<TimelineStat[]>(() => timelineStats(inFocus.value))

  const hosts = computed<TimelineHost[]>(() => timelineHosts(inFocus.value))

  watch(
    () => entries().length === 0,
    (empty) => {
      if (empty) {
        view.value = null
        selection.value = null
      }
    },
  )

  function zoomToSelection(): void {
    if (selection.value) {
      view.value = { ...selection.value }
      selection.value = null
    }
  }

  function resetView(): void {
    view.value = null
    selection.value = null
  }

  return { view, selection, extent, windowRange, focus, buckets, stats, hosts, zoomToSelection, resetView }
}
