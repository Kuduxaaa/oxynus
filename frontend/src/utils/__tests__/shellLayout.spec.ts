import { describe, expect, it } from 'vitest'
import { sidebarIsDrawer } from '@/utils/shellLayout'

describe('sidebar yield', () => {
  it('stays docked in a wide window, agent panel open or not', () => {
    expect(sidebarIsDrawer({ narrow: false, tight: false, agentShown: true })).toBe(false)
    expect(sidebarIsDrawer({ narrow: false, tight: false, agentShown: false })).toBe(false)
  })

  it('yields to a drawer in a tight window while the agent panel is open', () => {
    expect(sidebarIsDrawer({ narrow: false, tight: true, agentShown: true })).toBe(true)
  })

  it('stays docked in a tight window when the agent panel is closed', () => {
    expect(sidebarIsDrawer({ narrow: false, tight: true, agentShown: false })).toBe(false)
  })

  it('is always a drawer in a narrow window', () => {
    expect(sidebarIsDrawer({ narrow: true, tight: true, agentShown: false })).toBe(true)
  })
})
