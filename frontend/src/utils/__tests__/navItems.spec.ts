import { describe, expect, it } from 'vitest'
import { HOME_SECTIONS, PLANNED, PRIMARY, SETTINGS, VAULT_SECTIONS, isHomeView } from '@/utils/navItems'

describe('channel sections', () => {
  it('list every module exactly once, in a vault or in Home', () => {
    const listed = [...VAULT_SECTIONS, ...HOME_SECTIONS].flatMap((section) => section.items.map((item) => item.id))

    expect(new Set(listed).size).toBe(listed.length)
    expect([...listed].sort()).toEqual([...PRIMARY, ...PLANNED].map((item) => item.id).sort())
  })

  it('treat the shared modules and Settings as Home, vault modules as the vault', () => {
    expect(isHomeView('programs')).toBe(true)
    expect(isHomeView('agent')).toBe(true)
    expect(isHomeView(SETTINGS.id)).toBe(true)
    expect(isHomeView('proxy')).toBe(false)
    expect(isHomeView('vaults')).toBe(false)
  })
})
