import { describe, expect, it } from 'vitest'
import type { Engagement } from '@/api/types'
import { DAYS, editable, newWindow, toggleDay, zones } from '@/utils/engagement'

describe('engagement helpers', () => {
  it('toggles days in week order and never leaves a window empty', () => {
    const window = { days: ['wed' as const], start: '09:00', end: '18:00' }

    expect(toggleDay(window, 'mon').days).toEqual(['mon', 'wed'])
    expect(toggleDay(window, 'wed')).toBe(window)
    expect(newWindow().days).toEqual(DAYS.slice(0, 5))
  })

  it('copies the rules of a read engagement without the read-only parts', () => {
    const read: Engagement = {
      active_testing: true, windows: [{ days: ['mon'], start: '09:00', end: '18:00' }], timezone: 'UTC', starts_on: null, ends_on: null,
      daily_budget: 10, policy_version: 3, today: { day: '2026-11-30', used: 1, remaining: 9 }, refused_now: null,
    }
    const copy = editable(read)

    copy.windows[0].days.push('tue')

    expect(read.windows[0].days).toEqual(['mon'])
    expect(Object.keys(copy)).not.toContain('policy_version')
  })

  it('lists the current zone first', () => {
    expect(zones('Asia/Tbilisi')[0]).toBe('Asia/Tbilisi')
  })
})
