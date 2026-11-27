import { describe, expect, it } from 'vitest'
import { applyMarks, escapeRegex } from '../marks'

describe('escapeRegex', () => {
  it('escapes every regular expression metacharacter', () => {
    const special = '.*+?^${}()|[]\\'

    expect(new RegExp(escapeRegex(special)).test(`x${special}x`)).toBe(true)
  })
})

describe('applyMarks', () => {
  it('returns the same list when there is nothing to mark', () => {
    const list = [{ text: 'GET /', cls: 'tok-a' }]

    expect(applyMarks(list, [])).toBe(list)
    expect(applyMarks(list, [''])).toBe(list)
  })

  it('splits a token around each match and keeps its class', () => {
    const result = applyMarks([{ text: 'a=<x>&b=<x>', cls: 'tok-v' }], ['<x>'])

    expect(result).toEqual([
      { text: 'a=',  cls: 'tok-v' },
      { text: '<x>', cls: 'tok-v tok-mark' },
      { text: '&b=', cls: 'tok-v' },
      { text: '<x>', cls: 'tok-v tok-mark' },
    ])
  })

  it('treats needles as literal text', () => {
    const result = applyMarks([{ text: 'a.b axb', cls: '' }], ['a.b'])

    expect(result.filter((token) => token.cls.includes('tok-mark')).map((token) => token.text)).toEqual(['a.b'])
  })

  it('marks several needles in one pass', () => {
    const result = applyMarks([{ text: 'one two three', cls: '' }], ['one', 'three'])

    expect(result.filter((token) => token.cls.includes('tok-mark')).map((token) => token.text)).toEqual(['one', 'three'])
  })
})
