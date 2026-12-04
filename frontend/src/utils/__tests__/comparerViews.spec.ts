import { describe, expect, it } from 'vitest'
import type { Comparison } from '@/api/comparerTypes'
import type { FlowDetail } from '@/api/types'
import { diffLines, type DiffRow } from '../diff'
import { foldRows } from '../comparer'
import {
  BYTES_PER_ROW,
  BYTE_LIMIT,
  byteChangeStarts,
  byteRow,
  byteRowCount,
  differingRows,
  hexOffset,
  maskFlags,
  messageBytes,
  secretByteRanges,
} from '../comparerBytes'
import { bySavedOrder, comparisonTitle, sideLabel, withDefaults } from '../comparerOptions'
import { hunkLabel, unifiedLines, type UnifiedLine } from '../comparerUnified'

const TOKEN = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U'

function flow(overrides: Partial<FlowDetail> = {}): FlowDetail {
  return {
    id:               1,
    method:           'GET',
    url:              'https://example.com/a',
    scheme:           'https',
    host:             'example.com',
    path:             '/a',
    status_code:      200,
    http_version:     'HTTP/1.1',
    request_headers:  [['Host', 'example.com'], ['Authorization', `Bearer ${TOKEN}`]],
    request_body:     null,
    response_headers: [['Date', 'today'], ['Content-Type', 'text/plain']],
    response_body:    { encoding: 'utf-8', content: 'hello', size: 5, truncated: false },
    ...overrides,
  } as FlowDetail
}

function lines(left: string, right: string, collapse = false) {
  const result = diffLines(left, right)
  const display = foldRows(result.rows, { collapse, identical: false, openGaps: new Set() })

  return unifiedLines(display)
}

function signs(items: ReturnType<typeof unifiedLines>): string {
  return items.map((item) => (item.type === 'line' ? `${item.sign}${(item.side === 'left' ? item.row.left : item.row.right) ?? ''}` : item.type)).join('|')
}

describe('unifiedLines', () => {
  it('puts the lines of A before the lines of B in each change block', () => {
    expect(signs(lines('a\nb\nc\nd', 'a\nB\nC\nd'))).toBe(' a|-b|-c|+B|+C| d')
  })

  it('marks only the first line of a row as its scroll anchor', () => {
    const items = lines('a\nb', 'a\nB').filter((item): item is UnifiedLine => item.type === 'line')

    expect(items.map((item) => [item.sign, item.index, item.first])).toEqual([[' ', 0, true], ['-', 1, true], ['+', 1, false]])
  })

  it('keeps added and removed rows on their own side', () => {
    expect(signs(lines('a\nx', 'a'))).toBe(' a|-x')
    expect(signs(lines('a', 'a\ny'))).toBe(' a|+y')
  })

  it('folds unchanged context into gaps with hunk headers', () => {
    const left = Array.from({ length: 30 }, (_, index) => `l${index}`)
    const right = [...left]

    right[20] = 'changed'

    const items = lines(left.join('\n'), right.join('\n'), true)

    expect(items[0]).toEqual({ type: 'gap', start: 0, count: 17 })
    expect(items[1]).toEqual({ type: 'hunk', label: '@@ -18,13 +18,13 @@' })
    expect(items.filter((item) => item.type === 'hunk')).toHaveLength(1)
    expect(signs(items.slice(2, 7))).toBe(' l17| l18| l19|-l20|+changed')
  })

  it('adds no hunk header when nothing is folded', () => {
    expect(lines('a\nb', 'a\nc', true).some((item) => item.type === 'hunk')).toBe(false)
  })

  it('labels a hunk with the first line and count of each side', () => {
    const row = (left: number | null, right: number | null): DiffRow => ({ kind: 'same', left: 'x', right: 'x', leftNo: left, rightNo: right })
    const items: UnifiedLine[] = [
      { type: 'line', sign: ' ', side: 'left', row: row(4, 5), index: 0, first: true },
      { type: 'line', sign: '-', side: 'left', row: { ...row(5, null), kind: 'removed' }, index: 1, first: true },
    ]

    expect(hunkLabel(items)).toBe('@@ -4,2 +5,1 @@')
  })
})

describe('messageBytes', () => {
  const options = { part: 'response' as const, bodyOnly: false, ignored: new Set(['date']) }

  it('joins the kept head with CRLF and a blank line before the body', () => {
    const bytes = messageBytes(flow(), options)

    expect(new TextDecoder().decode(bytes.bytes)).toBe('HTTP/1.1 200\r\nContent-Type: text/plain\r\n\r\nhello')
    expect(bytes.truncated).toBe(false)
  })

  it('decodes base64 bodies to their bytes', () => {
    const bytes = messageBytes(flow({ response_body: { encoding: 'base64', content: btoa('\x00\xff'), size: 2, truncated: false } }), { ...options, bodyOnly: true })

    expect([...bytes.bytes]).toEqual([0, 255])
  })

  it('flags the bytes of credentials and nothing else', () => {
    const bytes = messageBytes(flow(), { part: 'request', bodyOnly: false, ignored: new Set() })
    const text = new TextDecoder().decode(bytes.bytes)
    const start = text.indexOf(TOKEN)
    const flagged = [...bytes.masked].map((flag, index) => (flag ? index : -1)).filter((index) => index >= 0)

    expect(flagged[0]).toBe(start)
    expect(flagged[flagged.length - 1]).toBe(start + TOKEN.length - 1)
    expect(bytes.masked[text.indexOf('Host')]).toBe(0)
  })

  it('cuts messages at the byte limit', () => {
    const content = 'x'.repeat(BYTE_LIMIT + 10)
    const bytes = messageBytes(flow({ response_body: { encoding: 'utf-8', content, size: content.length, truncated: false } }), { ...options, bodyOnly: true })

    expect(bytes.bytes.length).toBe(BYTE_LIMIT)
    expect(bytes.masked.length).toBe(BYTE_LIMIT)
    expect(bytes.truncated).toBe(true)
  })

  it('is empty for a missing side', () => {
    expect(messageBytes(null, options).bytes.length).toBe(0)
  })
})

describe('byte masking', () => {
  it('turns character spans into UTF-8 byte ranges', () => {
    const text = `é: x\nAuthorization: Bearer ${TOKEN}`
    const [range] = secretByteRanges(text)
    const encoded = new TextEncoder().encode(text)

    expect(new TextDecoder().decode(encoded.slice(range![0], range![1]))).toContain(TOKEN.slice(0, 10))
  })

  it('sets flags inside the ranges only, clipped to the length', () => {
    expect([...maskFlags(6, [[1, 3], [5, 9]])]).toEqual([0, 1, 1, 0, 0, 1])
  })

  it('never shows masked bytes unless revealed', () => {
    const a = { bytes: new TextEncoder().encode('secret!'), masked: maskFlags(7, [[0, 6]]), truncated: false }
    const b = { bytes: new TextEncoder().encode('public!'), masked: new Uint8Array(7), truncated: false }
    const hidden = byteRow(a, b, 0, false)
    const shown = byteRow(a, b, 0, true)

    const masked = hidden.left.filter((cell) => cell.present && cell.masked)

    expect(masked).toHaveLength(6)
    expect(masked.every((cell) => cell.hex === '••' && cell.ascii === '•')).toBe(true)
    expect(hidden.left.filter((cell) => cell.present && !cell.masked)).toEqual([expect.objectContaining({ hex: '21', ascii: '!', differs: false })])
    expect(shown.left.find((cell) => cell.present)).toMatchObject({ hex: '73', ascii: 's', masked: false })
  })
})

describe('byte rows', () => {
  const encode = (text: string) => ({ bytes: new TextEncoder().encode(text), masked: new Uint8Array(text.length), truncated: false })

  it('aligns inserted bytes instead of shifting the rest, 16 slots a row', () => {
    const a = encode('a'.repeat(40))
    const b = encode(`${'a'.repeat(17)}b${'a'.repeat(30)}`)

    expect(byteRowCount(a, b)).toBe(3)
    expect(differingRows(a, b)).toEqual([1])
    expect(byteChangeStarts([1, 2, 5])).toEqual([1, 5])
  })

  it('shows one inserted byte as one gap and keeps each side offset', () => {
    const a = encode(`${'x'.repeat(20)}abcdef${'y'.repeat(20)}`)
    const b = encode(`${'x'.repeat(20)}abZcdef${'y'.repeat(20)}`)
    const row = byteRow(a, b, 1, false)
    const changed = row.right.filter((cell) => cell.differs)

    expect(changed).toHaveLength(1)
    expect(changed[0]).toMatchObject({ hex: '5a', present: true })
    expect(row.left.filter((cell) => !cell.present && cell.differs)).toHaveLength(1)
    expect(byteRow(a, b, 2, false).differs).toBe(false)
    expect(byteRow(a, b, 2, false).offset).toBe(31)
    expect(byteRow(a, b, 2, false).offsetB).toBe(32)
  })

  it('pairs a changed byte with the byte it replaced', () => {
    const row = byteRow(encode('abcdef'), encode('abXdef'), 0, false)

    expect(row.left[2]).toMatchObject({ hex: '63', differs: true })
    expect(row.right[2]).toMatchObject({ hex: '58', differs: true })
    expect(row.left.filter((cell) => cell.present)).toHaveLength(6)
  })

  it('marks bytes beyond the shorter side as differing on the longer side', () => {
    const row = byteRow(encode('ab'), encode('abc'), 0, false)

    expect(row.left[2]).toMatchObject({ present: false, differs: true })
    expect(row.right[2]).toMatchObject({ hex: '63', present: true, differs: true })
    expect(row.left).toHaveLength(BYTES_PER_ROW)
    expect(row.differs).toBe(true)
  })

  it('shows non-printable bytes as dots and offsets as eight hex digits', () => {
    const row = byteRow(encode('\n'), encode('\n'), 0, false)

    expect(row.left[0]).toMatchObject({ hex: '0a', ascii: '.' })
    expect(hexOffset(4096)).toBe('00001000')
  })
})

describe('comparison options and labels', () => {
  it('fills missing options and drops unknown views', () => {
    const options = withDefaults({ view: 'hex' as never, part: 'request' })

    expect(options.view).toBe('split')
    expect(options.part).toBe('request')
    expect(options.ignored_headers).toContain('date')
  })

  it('names the working comparison and masks side paths', () => {
    expect(comparisonTitle(null)).toBe('Working comparison')
    expect(comparisonTitle({ saved: true, title: 'Login', id: 3 } as Comparison)).toBe('Login')
    expect(sideLabel(null)).toBe('empty')
    expect(sideLabel({ method: 'GET', host: 'a.test', path: `/x?token=${TOKEN}` } as never)).not.toContain(TOKEN)
  })

  it('orders saved comparisons pinned first, then newest change', () => {
    const item = (id: number, pinned: boolean, updated: string) => ({ id, pinned, updated_at: updated, created_at: updated }) as Comparison
    const sorted = [item(1, false, '2026-01-02'), item(2, true, '2026-01-01'), item(3, false, '2026-01-03')].sort(bySavedOrder)

    expect(sorted.map((entry) => entry.id)).toEqual([2, 3, 1])
  })
})
