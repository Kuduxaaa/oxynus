import { describe, expect, it } from 'vitest'
import type { Conversation } from '@/api/bridgeTypes'
import type { AttackSummary } from '@/api/intruderTypes'
import { conversationMenu } from '../menus/conversation'
import { attackMenu, comparisonMenu, hostMenu, tabMenu, viewMenu } from '../menus/proxy'
import { menuIds } from '../menus/types'

function attack(over: Partial<AttackSummary> = {}): AttackSummary {
  return { id: 7, name: 'Login brute', status: 'draft', active: false, ...over } as AttackSummary
}

describe('attack menu', () => {
  it('offers only the moves the status allows', () => {
    expect(menuIds(attackMenu(attack()))).toEqual(['open', 'rename', 'duplicate', 'link', 'attach', 'delete'])
    expect(menuIds(attackMenu(attack({ status: 'running' })))).toEqual(expect.arrayContaining(['pause', 'cancel']))
    expect(menuIds(attackMenu(attack({ status: 'running' })))).not.toContain('resume')
  })

  it('keeps resume disabled until the paused attack settles', () => {
    const resume = attackMenu(attack({ status: 'paused', active: true })).find((item) => item.id === 'resume')

    expect(resume?.disabled).toBe(true)
  })

  it('names a draft as something to set up', () => {
    expect(attackMenu(attack())[0]?.label).toBe('Open to set up')
  })
})

describe('host menu', () => {
  it('swaps filter for clear when the host is the filter', () => {
    expect(menuIds(hostMenu({ host: 'a.test', in_scope: false, count: 3 }, false))).toEqual(['filter', 'scan', 'browse', 'scope', 'exclude', 'copy'])
    expect(menuIds(hostMenu({ host: 'a.test', in_scope: true, count: 3 }, true))).toEqual(['clear', 'scan', 'browse', 'unscope', 'exclude', 'copy'])
  })
})

describe('workbench menus', () => {
  it('hands focus to the rename field and the in-row confirmation', () => {
    for (const items of [tabMenu(), comparisonMenu(false), viewMenu(false)]) {
      expect(items.filter((item) => item.handoff).map((item) => item.id)).toEqual(expect.arrayContaining(['rename']))
    }

    expect(comparisonMenu(true).find((item) => item.id === 'pin')?.label).toBe('Unpin')
    expect(comparisonMenu(false).find((item) => item.id === 'finding')?.disabled).toBe(false)
    expect(comparisonMenu(false, false).find((item) => item.id === 'finding')?.disabled).toBe(true)
    expect(viewMenu(false).at(-1)).toMatchObject({ id: 'delete', danger: true, separated: true })
  })

  it('offers reopening a closed Repeater tab', () => {
    expect(menuIds(tabMenu())).toEqual(['rename', 'duplicate', 'link', 'attach', 'close', 'reopen'])
  })
})

describe('conversation menu', () => {
  it('follows pin, sharing and archive state', () => {
    const conversation = { id: 1, title: 'Recon', pinned: true, share_context: false, archived_at: '2026-11-01T00:00:00Z' } as Conversation
    const labels = conversationMenu(conversation).map((item) => item.label)

    expect(labels).toEqual(['Open', 'Rename', 'Unpin', 'Share this view again', 'Restore'])
  })

  it('leaves Open and sharing out of the header menu', () => {
    const conversation = { id: 1, title: 'Recon', pinned: false, share_context: true, archived_at: null } as Conversation

    expect(menuIds(conversationMenu(conversation, true))).toEqual(['rename', 'pin', 'archive'])
  })
})
