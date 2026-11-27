import { describe, expect, it } from 'vitest'
import type { FlowDetail } from '@/api/types'
import { diffLines, type DiffRow } from '../diff'
import {
  DEFAULT_IGNORED,
  LONG_LINE,
  changeStarts,
  comparerBody,
  comparerText,
  diffCell,
  flowLabel,
  foldRows,
  headerChoices,
  toggleHeader,
} from '../comparer'

function flow(overrides: Partial<FlowDetail> = {}): FlowDetail {
  return {
    method:           'GET',
    url:              'https://example.com/a?b=1',
    scheme:           'https',
    host:             'example.com',
    path:             '/a?b=1',
    status_code:      200,
    http_version:     'HTTP/1.1',
    request_headers:  [['Host', 'example.com']],
    request_body:     null,
    response_headers: [['Date', 'today'], ['Content-Type', 'application/json']],
    response_body:    { encoding: 'utf-8', content: '{"a":1}', size: 7, truncated: false },
    ...overrides,
  } as FlowDetail
}

function same(count: number): DiffRow[] {
  return Array.from({ length: count }, (_, index) => ({ kind: 'same', left: `l${index}`, right: `l${index}`, leftNo: index + 1, rightNo: index + 1 }))
}

const CHANGED: DiffRow = { kind: 'changed', left: 'abc', right: 'abd', leftNo: 1, rightNo: 1 }

describe('comparerText', () => {
  const options = { part: 'response' as const, bodyOnly: false, pretty: false, ignored: new Set(['date']) }

  it('writes the status line, kept headers and body', () => {
    expect(comparerText(flow(), options)).toBe('HTTP/1.1 200\nContent-Type: application/json\n\n{"a":1}')
  })

  it('returns only the body in body-only mode', () => {
    expect(comparerText(flow(), { ...options, bodyOnly: true })).toBe('{"a":1}')
  })

  it('is empty without a flow', () => {
    expect(comparerText(null, options)).toBe('')
  })
})

describe('comparerBody', () => {
  it('replaces binary bodies with a placeholder', () => {
    expect(comparerBody({ encoding: 'base64', content: 'AAAA', size: 3, truncated: false }, true)).toBe('[binary body · 3 bytes]')
  })

  it('formats JSON only when pretty is on', () => {
    const body = { encoding: 'utf-8' as const, content: '{"a":1}', size: 7, truncated: false }

    expect(comparerBody(body, false)).toBe('{"a":1}')
    expect(comparerBody(body, true)).not.toBe('{"a":1}')
  })
})

describe('headers', () => {
  it('lists header names from both sides and flags differences', () => {
    const left = flow()
    const right = flow({ response_headers: [['Date', 'tomorrow'], ['Content-Type', 'application/json']] })

    expect(headerChoices(left, right, 'response')).toEqual([
      { name: 'content-type', differs: false },
      { name: 'date',         differs: true },
    ])
  })

  it('toggles a header in and out of the ignored list', () => {
    expect(toggleHeader(['Date'], 'date')).toEqual([])
    expect(toggleHeader([], 'age')).toEqual(['age'])
    expect(DEFAULT_IGNORED).toContain('date')
  })
})

describe('foldRows', () => {
  it('folds a long unchanged run between changes, keeping context', () => {
    const rows = [CHANGED, ...same(20), CHANGED]
    const list = foldRows(rows, { collapse: true, identical: false, openGaps: new Set() })

    expect(list.find((item) => item.type === 'gap')).toEqual({ type: 'gap', start: 4, count: 14 })
  })

  it('keeps an opened gap and never folds when collapse is off', () => {
    const rows = [CHANGED, ...same(20), CHANGED]

    expect(foldRows(rows, { collapse: true, identical: false, openGaps: new Set([4]) })).toHaveLength(22)
    expect(foldRows(rows, { collapse: false, identical: false, openGaps: new Set() })).toHaveLength(22)
  })
})

describe('changeStarts', () => {
  it('returns the first index of each change block', () => {
    const rows = diffLines('a\nb\nc\nd\ne', 'a\nx\ny\nd\nz').rows

    expect(changeStarts(rows)).toEqual([1, 4])
  })
})

describe('diffCell', () => {
  const options = { reveal: false, openLines: new Set<string>() }

  it('marks the changed characters of a changed line', () => {
    const cell = diffCell(CHANGED, 'right', 0, options)

    expect(cell.parts.some((part) => part.changed)).toBe(true)
    expect(cell.masked || cell.folded).toBe(false)
  })

  it('folds a long line until it is opened', () => {
    const row: DiffRow = { kind: 'same', left: 'x'.repeat(LONG_LINE + 10), right: 'x', leftNo: 1, rightNo: 1 }

    expect(diffCell(row, 'left', 0, options).folded).toBe(true)
    expect(diffCell(row, 'left', 0, { reveal: false, openLines: new Set(['0:left']) }).folded).toBe(false)
  })

  it('masks a credential until revealed', () => {
    const row: DiffRow = { kind: 'same', left: 'Authorization: Bearer abcdefghijklmnop1234', right: '', leftNo: 1, rightNo: 1 }

    expect(diffCell(row, 'left', 0, options).masked).toBe(true)
    expect(diffCell(row, 'left', 0, { ...options, reveal: true }).masked).toBe(false)
  })
})

describe('flowLabel', () => {
  it('shows host, path and query', () => {
    expect(flowLabel(flow())).toBe('example.com/a?b=1')
  })
})
