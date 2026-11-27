import { describe, expect, it } from 'vitest'
import { maskPieces } from '../secrets'
import { compileFind, findMatches, highlightLine, MAX_MATCHES } from '../viewer/find'
import { foldHiding, foldRanges, visibleLines } from '../viewer/folds'
import { gutterWidth, splitLines, textLines } from '../viewer/lines'

describe('splitLines', () => {
  it('splits pieces at line breaks and keeps classes', () => {
    const lines = splitLines([{ text: 'a\nb', cls: 'x' }, { text: 'c\n', cls: 'y' }, { text: '\nd', cls: '' }])

    expect(lines.map((line) => line.text)).toEqual(['a', 'bc', '', 'd'])
    expect(lines[1]!.pieces).toEqual([{ text: 'b', cls: 'x' }, { text: 'c', cls: 'y' }])
    expect(lines.map((line) => line.index)).toEqual([0, 1, 2, 3])
  })

  it('does not add an empty last line for a trailing break, and gives none for empty text', () => {
    expect(textLines('a\n').map((line) => line.text)).toEqual(['a'])
    expect(textLines('')).toEqual([])
  })

  it('sizes the gutter to the largest line number', () => {
    expect(gutterWidth(9)).toBe(2)
    expect(gutterWidth(12345)).toBe(5)
  })
})

describe('find', () => {
  const lines = textLines('Alpha beta\nbeta BETA\ngamma')

  it('finds plain text, case-insensitive by default', () => {
    const compiled = compileFind('beta', { caseSensitive: false, regex: false })

    expect(compiled && 'pattern' in compiled && findMatches(lines, compiled.pattern)).toEqual([
      { line: 0, start: 6, end: 10 },
      { line: 1, start: 0, end: 4 },
      { line: 1, start: 5, end: 9 },
    ])
  })

  it('respects case and regex options and escapes plain queries', () => {
    const exact = compileFind('BETA', { caseSensitive: true, regex: false })
    const pattern = compileFind('g.mma', { caseSensitive: false, regex: true })
    const literal = compileFind('g.mma', { caseSensitive: false, regex: false })

    expect(exact && 'pattern' in exact && findMatches(lines, exact.pattern)).toHaveLength(1)
    expect(pattern && 'pattern' in pattern && findMatches(lines, pattern.pattern)).toHaveLength(1)
    expect(literal && 'pattern' in literal && findMatches(lines, literal.pattern)).toHaveLength(0)
  })

  it('refuses unsafe or invalid patterns and empty queries', () => {
    expect(compileFind('', { caseSensitive: false, regex: true })).toBeNull()
    expect(compileFind('(a+)+$', { caseSensitive: false, regex: true })).toHaveProperty('error')
    expect(compileFind('(', { caseSensitive: false, regex: true })).toHaveProperty('error')
    expect(compileFind('x'.repeat(300), { caseSensitive: false, regex: false })).toHaveProperty('error')
  })

  it('skips empty matches and caps the count', () => {
    const empty = compileFind('x*', { caseSensitive: false, regex: true })
    const many = compileFind('a', { caseSensitive: false, regex: false })

    expect(empty && 'pattern' in empty && findMatches(textLines('abc'), empty.pattern)).toEqual([])
    expect(many && 'pattern' in many && findMatches(textLines('a'.repeat(MAX_MATCHES + 50)), many.pattern)).toHaveLength(MAX_MATCHES)
  })

  it('marks matches across pieces and flags the current one', () => {
    const pieces = [{ text: 'ab', cls: 'k' }, { text: 'cd', cls: '' }]
    const out = highlightLine(pieces, [{ line: 0, start: 1, end: 3 }], { line: 0, start: 1, end: 3 })

    expect(out).toEqual([
      { text: 'a', cls: 'k' },
      { text: 'b', cls: 'k tok-find is-current' },
      { text: 'c', cls: 'tok-find is-current' },
      { text: 'd', cls: '' },
    ])
  })

  it('never finds a masked secret (masking regression)', () => {
    const secret = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.c2lnbmF0dXJlc2lnbmF0dXJl'
    const masked = maskPieces([{ text: `Authorization: Bearer ${secret}\n`, cls: '' }]).pieces
    const compiled = compileFind('eyJhbGci', { caseSensitive: false, regex: false })

    expect(compiled && 'pattern' in compiled && findMatches(splitLines(masked), compiled.pattern)).toEqual([])
  })
})

describe('folds', () => {
  const json = ['{', '  "a": {', '    "b": [', '      1,', '      2', '    ],', '    "s": "{not a block"', '  },', '  "c": []', '}']

  it('finds nested JSON blocks and ignores brackets in strings and empty arrays', () => {
    expect([...foldRanges(json, 'json').entries()].sort((x, y) => x[0] - y[0])).toEqual([[0, 9], [1, 7], [2, 5]])
  })

  it('finds markup blocks by matching tags, skipping void and inline ones', () => {
    const markup = ['<html>', '  <body>', '    <br>', '    <p>', '      Hello', '    </p>', '  </body>', '</html>']

    expect([...foldRanges(markup, 'markup').entries()].sort((x, y) => x[0] - y[0])).toEqual([[0, 7], [1, 6], [3, 5]])
    expect(foldRanges(['plain'], 'text').size).toBe(0)
  })

  it('hides folded blocks and reports which fold hides a line', () => {
    const folds = foldRanges(json, 'json')

    expect(visibleLines(json.length, folds, new Set([1]))).toEqual([0, 1, 8, 9])
    expect(foldHiding(3, folds, new Set([1]))).toBe(1)
    expect(foldHiding(8, folds, new Set([1]))).toBeNull()
  })
})
