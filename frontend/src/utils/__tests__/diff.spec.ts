import { describe, expect, it } from 'vitest'
import { diffLines, inlineDiff } from '../diff'

describe('diffLines', () => {
  it('reports identical texts', () => {
    const result = diffLines('a\nb', 'a\nb')

    expect(result.added + result.removed + result.changed).toBe(0)
    expect(result.rows.every((row) => row.kind === 'same')).toBe(true)
  })

  it('pairs a replaced line as changed', () => {
    const result = diffLines('a\nx\nc', 'a\ny\nc')

    expect(result.changed).toBe(1)
    expect(result.rows[1]).toMatchObject({ kind: 'changed', left: 'x', right: 'y' })
  })

  it('separates added and removed lines', () => {
    expect(diffLines('a\nb', 'a\nb\nc').added).toBe(1)
    expect(diffLines('a\nb\nc', 'a\nc').removed).toBe(1)
  })

  it('ignores spacing differences on request but keeps the original text', () => {
    const result = diffLines('{  "a": 1 }', '{ "a": 1 }', { ignoreWhitespace: true })

    expect(result.changed).toBe(0)
    expect(result.rows[0]).toMatchObject({ left: '{  "a": 1 }', right: '{ "a": 1 }' })
  })

  it('treats spacing as a difference by default', () => {
    expect(diffLines('a  b', 'a b').changed).toBe(1)
  })
})

describe('inlineDiff', () => {
  it('marks only the changed words', () => {
    const { left, right } = inlineDiff('x-request-id: abc-123', 'x-request-id: abc-456')

    expect(left.filter((part) => part.changed).map((part) => part.text).join('')).toBe('123')
    expect(right.filter((part) => part.changed).map((part) => part.text).join('')).toBe('456')
  })

  it('reassembles both lines exactly', () => {
    const a = 'Date: Fri, 27 Nov 2026 02:46:07 GMT'
    const b = 'Date: Fri, 27 Nov 2026 02:46:06 GMT'
    const { left, right } = inlineDiff(a, b)

    expect(left.map((part) => part.text).join('')).toBe(a)
    expect(right.map((part) => part.text).join('')).toBe(b)
  })

  it('falls back to prefix and suffix for very long lines', () => {
    const a = `${'x '.repeat(400)}OLD${' y'.repeat(400)}`
    const b = `${'x '.repeat(400)}NEW${' y'.repeat(400)}`
    const { left } = inlineDiff(a, b)

    expect(left.filter((part) => part.changed).map((part) => part.text).join('')).toBe('OLD')
  })
})
