import { describe, expect, it } from 'vitest'
import { nextFocusIndex } from '../rovingFocus'

describe('nextFocusIndex', () => {
  it('moves and wraps vertically', () => {
    expect(nextFocusIndex(0, 3, 'ArrowDown')).toBe(1)
    expect(nextFocusIndex(2, 3, 'ArrowDown')).toBe(0)
    expect(nextFocusIndex(0, 3, 'ArrowUp')).toBe(2)
    expect(nextFocusIndex(1, 3, 'Home')).toBe(0)
    expect(nextFocusIndex(1, 3, 'End')).toBe(2)
  })

  it('uses left and right for horizontal lists only', () => {
    expect(nextFocusIndex(0, 3, 'ArrowRight', 'horizontal')).toBe(1)
    expect(nextFocusIndex(0, 3, 'ArrowDown', 'horizontal')).toBeNull()
    expect(nextFocusIndex(0, 3, 'ArrowRight')).toBeNull()
  })

  it('enters the list from outside and ignores other keys', () => {
    expect(nextFocusIndex(-1, 3, 'ArrowDown')).toBe(0)
    expect(nextFocusIndex(-1, 3, 'ArrowUp')).toBe(2)
    expect(nextFocusIndex(0, 3, 'Enter')).toBeNull()
    expect(nextFocusIndex(0, 0, 'ArrowDown')).toBeNull()
  })
})
