import { describe, expect, it } from 'vitest'
import { withNewColumns } from '@/composables/useFlowTablePrefs'
import type { ProxyEntry } from '@/types'
import {
  isFiltered,
  matchesFilters,
  matchesView,
  queryKey,
  toFlowQuery,
  toViewQuery,
  viewFilterCount,
  viewIdOf,
  type HistoryFilters,
} from '../historyQuery'
import { selectMode, selectRows, tagCoverage } from '../rowSelection'
import { TAG_COLORS, nextTagColor, tagHex, tagStyle } from '../tagColors'

function filters(change: Partial<HistoryFilters> = {}): HistoryFilters {
  return { search: '', methods: new Set(), statuses: new Set(), host: null, scope: 'all', tagIds: new Set(), ...change }
}

function row(change: Partial<ProxyEntry> = {}): ProxyEntry {
  return {
    id: 1, ts: 0, method: 'GET', scheme: 'https', host: 'api.example.com', port: 443, path: '/login', status: 200, size: 0, dur: 0,
    mime: '', is_https: true, in_scope: true, error: null, source: 'proxy', intercepted: false, edited: false, bookmarked: false, tag_ids: [],
    ...change,
  }
}

describe('toFlowQuery', () => {
  it('is empty without filters', () => {
    expect(toFlowQuery(filters())).toEqual({})
    expect(isFiltered(toFlowQuery(filters()))).toBe(false)
  })

  it('maps every filter to server parameters', () => {
    const query = toFlowQuery(filters({
      search:   ' login ',
      methods:  new Set(['POST', 'GET']),
      statuses: new Set(['5', '4']),
      host:     'api.example.com',
      scope:    'view:7',
      tagIds:   new Set([9, 3]),
    }))

    expect(query).toEqual({
      view_id: 7, host: ['api.example.com'], method: ['GET', 'POST'], search: 'login', tag: [3, 9], status_class: [4, 5],
    })
    expect(isFiltered(query)).toBe(true)
  })

  it('maps the scope views and keeps failed requests local', () => {
    expect(toFlowQuery(filters({ scope: 'in-scope' }))).toEqual({ in_scope: true })
    expect(toFlowQuery(filters({ scope: 'bookmarked' }))).toEqual({ bookmarked: true })
    expect(toFlowQuery(filters({ statuses: new Set(['4', 'error']) }))).toEqual({})
  })

  it('gives equal queries the same key', () => {
    expect(queryKey({ method: ['GET'], search: 'a' })).toBe(queryKey({ search: 'a', method: ['GET'] }))
    expect(viewIdOf('view:12')).toBe(12)
    expect(viewIdOf('bookmarked')).toBeNull()
  })
})

describe('live matching', () => {
  it('admits new rows that match the filters and view', () => {
    const view = { v: 1 as const, methods: ['GET'], hosts: ['api.example.com'] }

    expect(matchesFilters(row(), filters({ search: 'LOG' }), view)).toBe(true)
    expect(matchesFilters(row({ method: 'POST' }), filters(), view)).toBe(false)
    expect(matchesFilters(row(), filters({ scope: 'bookmarked' }), null)).toBe(false)
    expect(matchesFilters(row({ error: 'boom', status: 0 }), filters({ statuses: new Set(['error']) }), null)).toBe(true)
    expect(matchesView(row({ status: 404, tag_ids: [3] }), { v: 1, status_classes: [4], tag_ids: [3, 8] })).toBe(true)
  })
})

describe('toViewQuery', () => {
  it('saves current filters on top of an open view', () => {
    const base = { v: 1 as const, methods: ['POST'], hosts: ['a.test'], tag_ids: [2], search: 'x', in_scope: true, bookmarked: null }
    const query = toViewQuery(filters({ methods: new Set(['GET']), statuses: new Set(['5', 'error']), scope: 'bookmarked' }), base)

    expect(query).toEqual({
      v: 1, methods: ['GET'], status_classes: [5], hosts: ['a.test'], in_scope: true, search: 'x', tag_ids: [2], bookmarked: true,
    })
    expect(viewFilterCount(query)).toBe(7)
  })
})

describe('row selection', () => {
  const ordered = [50, 40, 30, 20, 10]

  it('selects, toggles and extends in table order', () => {
    expect(selectRows(new Set(), ordered, 40, null, 'single')).toEqual(new Set([40]))
    expect(selectRows(new Set([40]), ordered, 20, 40, 'toggle')).toEqual(new Set([40, 20]))
    expect(selectRows(new Set([40]), ordered, 20, 40, 'range')).toEqual(new Set([40, 30, 20]))
    expect(selectRows(new Set([40]), ordered, 99, 40, 'single')).toEqual(new Set([40]))
  })

  it('reads the mode from the pointer event', () => {
    expect(selectMode({ shiftKey: true, ctrlKey: false, metaKey: false })).toBe('range')
    expect(selectMode({ shiftKey: false, ctrlKey: false, metaKey: true })).toBe('toggle')
    expect(selectMode({ shiftKey: false, ctrlKey: false, metaKey: false })).toBe('single')
  })

  it('reports tag coverage of a selection', () => {
    expect(tagCoverage([{ tag_ids: [1] }, { tag_ids: [1, 2] }], 1)).toBe('all')
    expect(tagCoverage([{ tag_ids: [1] }, { tag_ids: [2] }], 1)).toBe('some')
    expect(tagCoverage([{ tag_ids: [] }], 1)).toBe('none')
  })
})

describe('tag colours', () => {
  it('matches the backend palette', () => {
    expect(TAG_COLORS.map((color) => color.value)).toEqual(['gray', 'red', 'orange', 'amber', 'green', 'teal', 'blue', 'violet', 'pink'])
    expect(tagHex('unknown')).toBe(tagHex('gray'))
    expect(tagStyle('red').color).toBe(tagHex('red'))
    expect(nextTagColor(0)).toBe('red')
    expect(nextTagColor(8)).toBe('red')
  })
})

describe('column order', () => {
  it('adds new columns in their default place', () => {
    expect(withNewColumns(['id', 'method', 'host', 'path', 'status'])).toEqual([
      'star', 'id', 'method', 'host', 'path', 'tags', 'status', 'mime', 'size', 'duration', 'source', 'time',
    ])
    expect(withNewColumns(['path', 'id', 'gone'])[0]).toBe('star')
  })
})
