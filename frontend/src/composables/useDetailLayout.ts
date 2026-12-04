/**
 * Layout preference of a table with a detail (HTTP history, Intruder
 * results): where the detail opens, the table's share in the Bottom
 * layout and the request's share when request and response sit side by
 * side.
 *
 * One instance per tool, shared by the toolbar switch, the Alt+L
 * shortcut and the palette command. The values are interface
 * preferences, remembered in localStorage under `phantom.layout.<key>`.
 * `effective` adds what the room allows: with the agent panel open and
 * a narrow main area Bottom is shown, while the stored choice stays.
 * The state lives in a detached effect scope, so it keeps saving after
 * the component that first asked for it is gone.
 */

import { useViewport } from '@/composables/useViewport'
import { useElementSize, useLocalStorage } from '@vueuse/core'
import { computed, effectScope, type ComputedRef, type Ref, type WritableComputedRef } from 'vue'
import { useAgentPanel } from './usePanels'
import {
  clampRatio,
  DETAIL_MIN_HEIGHT,
  effectiveLayout,
  MESSAGE_SPLIT,
  otherLayout,
  parseLayout,
  TABLE_MIN_HEIGHT,
  TABLE_SPLIT,
  type DetailLayout,
  type EffectiveLayout,
  type RatioLimits,
} from '@/utils/detailLayout'

export interface DetailGrid {
  state:     DetailLayoutState
  effective: ComputedRef<EffectiveLayout>
  below:     ComputedRef<boolean>
  rows:      ComputedRef<Record<string, string> | undefined>
}

export interface DetailLayoutState {
  chosen:       WritableComputedRef<DetailLayout>
  tableRatio:   WritableComputedRef<number>
  messageRatio: WritableComputedRef<number>
  toggle:       () => void
}

const states = new Map<string, DetailLayoutState>()

/**
 * A remembered share, always read back inside its limits.
 */
function storedRatio(key: string, limits: RatioLimits): WritableComputedRef<number> {
  const stored = useLocalStorage<number>(key, limits.reset)

  return computed<number>({
    get: () => clampRatio(Number(stored.value), limits),
    set: (value) => {
      stored.value = clampRatio(value, limits)
    },
  })
}

/**
 * The stored choice and shares of one tool, with the toggle.
 */
function createState(key: string): DetailLayoutState {
  const stored = useLocalStorage<string>(`phantom.layout.${key}`, 'bottom')

  const chosen = computed<DetailLayout>({
    get: () => parseLayout(stored.value),
    set: (value) => {
      stored.value = value
    },
  })

  return {
    chosen,
    tableRatio:   storedRatio(`phantom.layout.${key}.table`, TABLE_SPLIT),
    messageRatio: storedRatio(`phantom.layout.${key}.messages`, MESSAGE_SPLIT),
    toggle:       () => {
      chosen.value = otherLayout(chosen.value)
    },
  }
}

/**
 * The shared layout state of one tool.
 *
 * Args:
 *     key: Stable name of the tool, used for the storage keys.
 */
export function useDetailLayout(key: string): DetailLayoutState {
  const existing = states.get(key)

  if (existing) {
    return existing
  }

  const state = effectScope(true).run(() => createState(key))!

  states.set(key, state)

  return state
}

/**
 * The layout shown for a tool whose main area is `width` pixels wide.
 */
export function useEffectiveLayout(state: DetailLayoutState, width: Ref<number>): ComputedRef<EffectiveLayout> {
  const agent = useAgentPanel()

  return computed<EffectiveLayout>(() => effectiveLayout({
    chosen:    state.chosen.value,
    agentOpen: !agent.collapsed.value,
    width:     width.value,
  }))
}

/**
 * Everything a table-and-detail pane needs to lay itself out: the shared
 * state, the effective layout for the pane's measured width, whether
 * the detail is below, and the grid rows of the body while a detail is
 * open below (table share, the divider, then the detail, each part with
 * its minimum height).
 *
 * Args:
 *     key: Stable name of the tool, as for `useDetailLayout`.
 *     pane: The pane element, measured for the effective layout.
 *     open: Whether a detail is open.
 *     overlayWhenNarrow: In a narrow window the detail is never below the
 *         table: the tool shows it beside, which its own styles turn into
 *         a full-screen sheet over the table.
 */
export function useDetailGrid(key: string, pane: Ref<HTMLElement | null>, open: () => boolean, overlayWhenNarrow = false): DetailGrid {
  const state = useDetailLayout(key)
  const { width } = useElementSize(pane)
  const effective = useEffectiveLayout(state, width)
  const { narrow } = useViewport()
  const below = computed<boolean>(() => effective.value.layout === 'bottom' && !(overlayWhenNarrow && narrow.value))

  const rows = computed<Record<string, string> | undefined>(() => {
    if (!below.value || !open()) {
      return undefined
    }

    const share = state.tableRatio.value

    return { gridTemplateRows: `minmax(${TABLE_MIN_HEIGHT}px, ${share}fr) 10px minmax(${DETAIL_MIN_HEIGHT}px, ${1 - share}fr)` }
  })

  return { state, effective, below, rows }
}
