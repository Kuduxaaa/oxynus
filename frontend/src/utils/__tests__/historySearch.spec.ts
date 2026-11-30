import { describe, expect, it } from 'vitest'
import { parseSearch, rowMatchesSearch } from '@/utils/historySearch'

const row = { host: 'app.test', path: '/api/login', mime: 'application/json', ts: Date.parse('2026-11-30T12:00:00Z'), source: 'proxy' as const }

describe('history search language', () => {
  it('parses words, operators and quotes like the backend', () => {
    const terms = parseSearch('login type:JSON body:"session expired" since:2026-11-30 until:2026-11-30T18:00 color:red')

    expect(terms).toEqual({
      text: 'login color:red', mime: 'json', body: 'session expired',
      since: Date.parse('2026-11-30T00:00:00Z'), until: Date.parse('2026-11-30T18:00:00Z'), source: null, label: null,
    })
    expect(parseSearch('source:repeater').source).toBe('replay')
    expect(parseSearch('until:2026-11-30').until).toBe(Date.parse('2026-12-01T00:00:00Z'))
    expect(parseSearch('since:yesterday').text).toBe('since:yesterday')
  })

  it('tests a live row, never by body', () => {
    expect(rowMatchesSearch(row, 'login type:json since:2026-11-30')).toBe(true)
    expect(rowMatchesSearch(row, 'type:html')).toBe(false)
    expect(rowMatchesSearch(row, 'until:2026-11-29')).toBe(false)
    expect(rowMatchesSearch(row, 'body:token')).toBe(false)
    expect(rowMatchesSearch(row, 'source:browser')).toBe(true)
    expect(rowMatchesSearch(row, 'source:repeater')).toBe(false)
    expect(rowMatchesSearch(row, '')).toBe(true)
  })

  it('matches session labels case-insensitively, and label:none the unlabelled', () => {
    expect(rowMatchesSearch({ ...row, label: 'Admin' }, 'label:admin')).toBe(true)
    expect(rowMatchesSearch({ ...row, label: 'Admin' }, 'label:guest')).toBe(false)
    expect(rowMatchesSearch({ ...row, label: null }, 'label:none')).toBe(true)
    expect(rowMatchesSearch({ ...row, label: 'Admin' }, 'label:none')).toBe(false)
  })
})
