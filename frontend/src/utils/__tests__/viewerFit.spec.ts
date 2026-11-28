import { describe, expect, it } from 'vitest'
import { FULL_TOOLBAR, NARROW_VIEWER, fitToolbar, isNarrowViewer, wrapPreference } from '@/utils/viewer/fit'

describe('message viewer fit', () => {
  it('treats an unmeasured viewer as wide', () => {
    expect(isNarrowViewer(0)).toBe(false)
    expect(wrapPreference(0)).toBe('wrap')
  })

  it('uses the narrow wrap preference below the threshold', () => {
    expect(wrapPreference(380)).toBe('wrapNarrow')
    expect(wrapPreference(NARROW_VIEWER - 1)).toBe('wrapNarrow')
    expect(wrapPreference(NARROW_VIEWER)).toBe('wrap')
  })

  it('keeps the full toolbar while it fits on one row', () => {
    expect(fitToolbar(FULL_TOOLBAR, 420, 400)).toEqual(FULL_TOOLBAR)
    expect(fitToolbar(FULL_TOOLBAR, 0, 900)).toEqual(FULL_TOOLBAR)
  })

  it('turns compact when the full row does not fit, remembering what it needs', () => {
    expect(fitToolbar(FULL_TOOLBAR, 380, 430)).toEqual({ compact: true, needs: 430 })
  })

  it('stays compact until the toolbar is as wide as the full row needs', () => {
    const compact = { compact: true, needs: 430 }

    expect(fitToolbar(compact, 429, null)).toEqual(compact)
    expect(fitToolbar(compact, 430, null)).toEqual(FULL_TOOLBAR)
  })
})
