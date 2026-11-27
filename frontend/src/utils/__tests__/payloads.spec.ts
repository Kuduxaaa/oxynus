import { describe, expect, it } from 'vitest'
import { csvColumnValue, decodeDelimiter, exportUrl, hasMaskedSecret, nextSelection, toSelection } from '../payloads'
import { placeholder } from '../secrets'

describe('decodeDelimiter', () => {
  it.each([
    ['||', '||'],
    ['\\r\\n', '\r\n'],
    ['\\t', '\t'],
    ['\\0', '\0'],
    ['\\x1e', '\x1e'],
    ['\\u2028', ' '],
    ['a\\\\b', 'a\\b'],
  ])('decodes %j', (raw, value) => {
    expect(decodeDelimiter(raw)).toEqual({ value })
  })

  it.each([[''], ['\\q'], ['\\x1'], ['x'.repeat(65)]])('rejects %j', (raw) => {
    expect(decodeDelimiter(raw)).toHaveProperty('error')
  })
})

describe('exportUrl', () => {
  it('builds vault-tree links with the separator only where it applies', () => {
    expect(exportUrl(1, 3, 'txt')).toBe('/api/v1/vaults/1/payloads/collections/3/export?format=txt&separator=newline')
    expect(exportUrl(1, 3, 'json', 'comma')).toBe('/api/v1/vaults/1/payloads/collections/3/export?format=json')
    expect(exportUrl(2, 9, 'txt', 'custom', '\\r\\n')).toBe(
      '/api/v1/vaults/2/payloads/collections/9/export?format=txt&separator=custom&delimiter=%5Cr%5Cn',
    )
  })
})

describe('nextSelection', () => {
  const start = new Set([2])

  it('selects, toggles and extends', () => {
    expect([...nextSelection(start, 5, 2, 'single')]).toEqual([5])
    expect([...nextSelection(start, 5, 2, 'toggle')].sort()).toEqual([2, 5])
    expect([...nextSelection(start, 2, 2, 'toggle')]).toEqual([])
    expect([...nextSelection(start, 5, 2, 'range')].sort()).toEqual([2, 3, 4, 5])
    expect([...nextSelection(new Set(), 1, 4, 'range')].sort()).toEqual([1, 2, 3, 4])
  })
})

describe('toSelection', () => {
  it('compresses indices into end-exclusive ranges', () => {
    expect(toSelection([5, 1, 2, 3, 9], 20)).toEqual({ ranges: [{ start: 1, end: 4 }, { start: 5, end: 6 }, { start: 9, end: 10 }] })
    expect(toSelection([0, 1, 2], 3)).toEqual({ all: true })
    expect(toSelection([], 3)).toEqual({ ranges: [] })
  })
})

describe('hasMaskedSecret', () => {
  it('recognises the shared placeholder only', () => {
    expect(hasMaskedSecret(`Bearer ${placeholder('abcdefgh', 'Bearer')}`)).toBe(true)
    expect(hasMaskedSecret(placeholder('x'.repeat(2000), 'JWT'))).toBe(true)
    expect(hasMaskedSecret('<svg onload=alert(1)>')).toBe(false)
    expect(hasMaskedSecret('••• not a placeholder')).toBe(false)
  })
})

describe('csvColumnValue', () => {
  it('maps blank, numbers and header names', () => {
    expect(csvColumnValue('', false)).toBeNull()
    expect(csvColumnValue(' 1 ', false)).toBe(0)
    expect(csvColumnValue('3', true)).toBe(2)
    expect(csvColumnValue('payload', true)).toBe('payload')
    expect(csvColumnValue('payload', false)).toBeNull()
  })
})
