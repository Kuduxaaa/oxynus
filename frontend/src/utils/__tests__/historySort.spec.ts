import { describe, expect, it } from 'vitest'
import type { ProxyEntry } from '@/types'
import { isFiltered } from '../historyQuery'
import { nextPage, sortQuery } from '../historySort'

const row = { id: 42, method: 'POST', host: 'api.test', status: 0, size: 512, dur: 0 } as ProxyEntry

describe('history sort', () => {
  it('leaves the default order and loaded-only columns to the live list', () => {
    expect(sortQuery([{ id: 'id', desc: true }])).toEqual({})
    expect(sortQuery([{ id: 'path', desc: false }])).toEqual({})
    expect(sortQuery([])).toEqual({})
    expect(isFiltered(sortQuery([{ id: 'time', desc: true }]))).toBe(false)
  })

  it('sends server-sortable columns to the backend', () => {
    expect(sortQuery([{ id: 'size', desc: true }])).toEqual({ sort: 'size', order: 'desc' })
    expect(sortQuery([{ id: 'time', desc: false }])).toEqual({ sort: 'id', order: 'asc' })
    expect(isFiltered(sortQuery([{ id: 'status', desc: false }]))).toBe(true)
  })

  it('builds the next cursor the way the backend compares values', () => {
    expect(nextPage({ sort: 'size' }, row)).toEqual({ before_id: 42, sort_value: '512' })
    expect(nextPage({ sort: 'status' }, row)).toEqual({ before_id: 42, sort_value: '0' })
    expect(nextPage({ sort: 'host' }, row)).toEqual({ before_id: 42, sort_value: 'api.test' })
    expect(nextPage({}, row)).toEqual({ before_id: 42 })
  })
})
