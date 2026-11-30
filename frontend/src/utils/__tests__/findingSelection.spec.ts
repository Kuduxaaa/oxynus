import { describe, expect, it } from 'vitest'
import { clicked, emptySelection, visibleOnly } from '../findingSelection'

const ORDER = [5, 3, 9, 1, 7]

describe('finding selection', () => {
  it('toggles single rows and selects shift ranges in shown order', () => {
    let state = clicked(emptySelection(), 3, ORDER, false)
    state = clicked(state, 1, ORDER, true)

    expect([...state.ids].sort((a, b) => a - b)).toEqual([1, 3, 9])

    state = clicked(state, 9, ORDER, false)

    expect(state.ids.has(9)).toBe(false)
    expect(state.anchor).toBe(9)
  })

  it('keeps only rows still shown', () => {
    const state = { ids: new Set([5, 3, 2]), anchor: 2 }

    expect(visibleOnly(state, ORDER)).toEqual({ ids: new Set([5, 3]), anchor: null })
  })
})
