import { describe, expect, it } from 'vitest'
import { ariaSort, nextSort, sortRows } from '@/utils/tableSort'

describe('table sorting', () => {
  it('starts a new column in its initial order and reverses the same column', () => {
    expect(nextSort({ key: null, order: 'asc' }, 'size', 'desc')).toEqual({ key: 'size', order: 'desc' })
    expect(nextSort({ key: 'size', order: 'desc' }, 'size')).toEqual({ key: 'size', order: 'asc' })
    expect(nextSort({ key: 'size', order: 'asc' }, 'name')).toEqual({ key: 'name', order: 'asc' })
    expect(ariaSort({ key: 'name', order: 'desc' }, 'name')).toBe('descending')
    expect(ariaSort({ key: 'name', order: 'desc' }, 'size')).toBe('none')
  })

  it('compares numerically, keeps empty values last and ties stable', () => {
    const rows = [{ v: 'item10' }, { v: '' }, { v: 'item2' }, { v: null }, { v: 'Item2' }]

    expect(sortRows(rows, (row) => row.v, 'asc').map((row) => row.v)).toEqual(['item2', 'Item2', 'item10', '', null])
    expect(sortRows(rows, (row) => row.v, 'desc').map((row) => row.v)).toEqual(['item10', 'item2', 'Item2', '', null])
    expect(sortRows([{ n: 3 }, { n: 20 }, { n: 1 }], (row) => row.n, 'desc').map((row) => row.n)).toEqual([20, 3, 1])
  })
})
