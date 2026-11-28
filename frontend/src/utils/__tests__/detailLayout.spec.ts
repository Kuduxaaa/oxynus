import { describe, expect, it } from 'vitest'
import {
  clampRatio,
  effectiveLayout,
  isLayoutShortcut,
  MESSAGE_SPLIT,
  otherLayout,
  parseLayout,
  sideBySide,
  TABLE_SPLIT,
} from '@/utils/detailLayout'

const KEY = { altKey: true, ctrlKey: false, metaKey: false, shiftKey: false, code: 'KeyL' }

describe('effective detail layout', () => {
  it('keeps the chosen layout when there is room', () => {
    expect(effectiveLayout({ chosen: 'right', agentOpen: false, width: 900 })).toEqual({ layout: 'right', forced: false })
    expect(effectiveLayout({ chosen: 'right', agentOpen: true, width: 1400 })).toEqual({ layout: 'right', forced: false })
    expect(effectiveLayout({ chosen: 'bottom', agentOpen: true, width: 700 })).toEqual({ layout: 'bottom', forced: false })
  })

  it('shows Bottom over a chosen Right while the agent panel squeezes the main area', () => {
    expect(effectiveLayout({ chosen: 'right', agentOpen: true, width: 1099 })).toEqual({ layout: 'bottom', forced: true })
    expect(effectiveLayout({ chosen: 'right', agentOpen: true, width: 1100 })).toEqual({ layout: 'right', forced: false })
  })

  it('keeps the choice before the area is measured', () => {
    expect(effectiveLayout({ chosen: 'right', agentOpen: true, width: 0 })).toEqual({ layout: 'right', forced: false })
  })
})

describe('request and response placement', () => {
  it('puts them side by side from 900px and as tabs below', () => {
    expect(sideBySide(900)).toBe(true)
    expect(sideBySide(1600)).toBe(true)
    expect(sideBySide(899)).toBe(false)
    expect(sideBySide(0)).toBe(true)
  })
})

describe('split ratios', () => {
  it('clamps to the limits', () => {
    expect(clampRatio(0.05, TABLE_SPLIT)).toBe(TABLE_SPLIT.min)
    expect(clampRatio(0.95, TABLE_SPLIT)).toBe(TABLE_SPLIT.max)
    expect(clampRatio(0.6, TABLE_SPLIT)).toBe(0.6)
    expect(clampRatio(0.1, MESSAGE_SPLIT)).toBe(0.25)
  })

  it('falls back to the reset value for a damaged preference', () => {
    expect(clampRatio(Number.NaN, TABLE_SPLIT)).toBe(0.55)
    expect(clampRatio(Number('abc'), MESSAGE_SPLIT)).toBe(0.5)
    expect(clampRatio(Number.POSITIVE_INFINITY, TABLE_SPLIT)).toBe(0.55)
  })

  it('resets the table to 55/45 and the messages to an even split', () => {
    expect(TABLE_SPLIT.reset).toBe(0.55)
    expect(MESSAGE_SPLIT.reset).toBe(0.5)
  })
})

describe('layout preference', () => {
  it('defaults to Bottom and toggles', () => {
    expect(parseLayout('right')).toBe('right')
    expect(parseLayout('bottom')).toBe('bottom')
    expect(parseLayout('sideways')).toBe('bottom')
    expect(parseLayout(null)).toBe('bottom')
    expect(otherLayout('bottom')).toBe('right')
    expect(otherLayout('right')).toBe('bottom')
  })

  it('matches Alt+L only', () => {
    expect(isLayoutShortcut(KEY)).toBe(true)
    expect(isLayoutShortcut({ ...KEY, ctrlKey: true })).toBe(false)
    expect(isLayoutShortcut({ ...KEY, shiftKey: true })).toBe(false)
    expect(isLayoutShortcut({ ...KEY, altKey: false })).toBe(false)
    expect(isLayoutShortcut({ ...KEY, code: 'KeyK' })).toBe(false)
  })
})
