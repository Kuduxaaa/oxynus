import { describe, expect, it } from 'vitest'
import { PRIMARY } from '@/utils/navItems'
import { keysText, shortcutKeys, shortcuts } from '@/utils/shortcuts'

describe('shortcut registry', () => {
  it('shows Mod as Ctrl or ⌘ by platform', () => {
    expect(keysText(['Mod', 'K'], false)).toBe('Ctrl K')
    expect(keysText(['Mod', 'K'], true)).toBe('⌘ K')
    expect(keysText(['Alt', 'L'], true)).toBe('⌥ L')
    expect(shortcutKeys('agent', false)).toBe('Ctrl .')
    expect(shortcutKeys('unknown')).toBe('')
  })

  it('lists every page chord of the rail once, with unique ids', () => {
    const all = shortcuts()
    const ids = all.map((item) => item.id)

    expect(new Set(ids).size).toBe(ids.length)

    for (const item of PRIMARY) {
      expect(all.find((entry) => entry.id === `go-${item.id}`)?.keys).toEqual(item.shortcut.split(' '))
    }

    expect(all.every((item) => item.label.length > 0)).toBe(true)
  })
})
