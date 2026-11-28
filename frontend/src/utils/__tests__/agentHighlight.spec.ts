import { describe, expect, it } from 'vitest'
import { documentRange, lineRange, readableLine, readableTargets, shownMatches, textRange } from '@/utils/uiControl/highlight'
import { spanOf } from '@/utils/uiControl/readMark'
import { highlightLine } from '@/utils/viewer/find'

const NOTE = '# Checklist\n- [ ] Check **login** rate limits\n- [x] Login reset\n\nDone'

describe('note highlight ranges', () => {
  it('finds the nth occurrence, case-insensitively', () => {
    expect(textRange(NOTE, 'login')).toEqual({ from: 26, to: 31 })
    expect(textRange(NOTE, 'login', 2)).toEqual({ from: 52, to: 57 })
    expect(textRange(NOTE, 'login', 3)).toBeNull()
    expect(textRange(NOTE, '')).toBeNull()
  })

  it('covers whole lines and clamps the end', () => {
    expect(lineRange('a\nbb\nccc', 2)).toEqual({ from: 2, to: 4 })
    expect(lineRange('a\nbb\nccc', 2, 9)).toEqual({ from: 2, to: 8 })
    expect(lineRange('a\nbb', 5)).toBeNull()
    expect(documentRange(NOTE, { line_start: 1 })).toEqual({ from: 0, to: 11 })
    expect(documentRange(NOTE, { text: 'done' })).toEqual({ from: NOTE.length - 4, to: NOTE.length })
  })
})

describe('viewer highlight matches', () => {
  const lines = [
    { index: 0, text: 'GET / HTTP/1.1' },
    { index: 1, text: 'Authorization: Bearer ••••••' },
    { index: 2, text: '' },
    { index: 3, text: 'authorization=x' },
  ]

  it('marks one occurrence on what is shown', () => {
    expect(shownMatches(lines, { text: 'authorization' })).toEqual([{ line: 1, start: 0, end: 13, agent: true }])
    expect(shownMatches(lines, { text: 'Authorization', occurrence: 2 })).toEqual([{ line: 3, start: 0, end: 13, agent: true }])
    expect(shownMatches(lines, { text: 'secret-token' })).toEqual([])
  })

  it('marks every non-empty line of a range', () => {
    expect(shownMatches(lines, { line_start: 2, line_end: 4 }).map((match) => match.line)).toEqual([1, 3])
  })

  it('draws agent matches with their own class', () => {
    const pieces = highlightLine([{ text: 'Authorization: x', cls: 'tok-key' }], [{ line: 1, start: 0, end: 13, agent: true }], null)

    expect(pieces[0]).toEqual({ text: 'Authorization', cls: 'tok-key tok-agent' })
  })
})

describe('reading view highlight', () => {
  it('strips Markdown markers from lines', () => {
    expect(readableLine('- [ ] Check **login** rate limits')).toBe('Check login rate limits')
    expect(readableLine('## Scope')).toBe('Scope')
    expect(readableTargets(NOTE, { line_start: 2, line_end: 3 })).toEqual({ start: 'Check login rate limits', end: 'Login reset', occurrence: 1 })
  })

  it('spans from the nth start to the following end', () => {
    const shown = 'ChecklistCheck login rate limitsLogin reset'

    expect(spanOf(shown, { start: 'login', end: 'login', occurrence: 2 })).toEqual({ from: 32, to: 37 })
    expect(spanOf(shown, { start: 'check login', end: 'reset', occurrence: 1 })).toEqual({ from: 9, to: shown.length })
    expect(spanOf(shown, { start: 'missing', end: 'missing', occurrence: 1 })).toBeNull()
  })
})
