import { describe, expect, it } from 'vitest'
import { DEFAULT_THEME, parseTheme, resolveTheme, THEME_PREFERENCES } from '../theme'

describe('parseTheme', () => {
  it.each(THEME_PREFERENCES)('keeps the known preference %s', (value) => {
    expect(parseTheme(value)).toBe(value)
  })

  it.each([null, undefined, '', 'Light', 'sepia', 1, {}])('falls back to dark for %s', (value) => {
    expect(parseTheme(value)).toBe('dark')
    expect(DEFAULT_THEME).toBe('dark')
  })
})

describe('resolveTheme', () => {
  it('uses an explicit preference whatever the system asks', () => {
    expect(resolveTheme('dark', false)).toBe('dark')
    expect(resolveTheme('light', true)).toBe('light')
  })

  it('follows the system scheme for system', () => {
    expect(resolveTheme('system', true)).toBe('dark')
    expect(resolveTheme('system', false)).toBe('light')
  })
})
