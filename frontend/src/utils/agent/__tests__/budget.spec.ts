import { describe, expect, it } from 'vitest'
import { budgetLine, budgetTone, compact } from '../budget'

describe('agent token budget', () => {
  it('shows only the budgets that are set', () => {
    expect(budgetLine(12_400, 200_000, 3_100, 50_000)).toBe('12.4k / 200k today · 3.1k / 50k here')
    expect(budgetLine(900, null, 900, 10_000)).toBe('900 / 10k here')
    expect(budgetLine(900, null, 900, null)).toBeNull()
    expect(compact(2_500_000)).toBe('2.5M')
  })

  it('warns near and past a limit', () => {
    expect(budgetTone(100, 1000, 0, null)).toBe('')
    expect(budgetTone(850, 1000, 0, null)).toBe('is-near')
    expect(budgetTone(0, null, 60_000, 50_000)).toBe('is-over')
  })
})
