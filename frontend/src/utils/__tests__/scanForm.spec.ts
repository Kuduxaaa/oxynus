import { describe, expect, it } from 'vitest'
import { defaultUrl, parseHeaders, toInt, toggle } from '../scanForm'

describe('scan form helpers', () => {
  it('builds the default start URL', () => {
    expect(defaultUrl({ identifier: 'api.example.com' } as never)).toBe('https://api.example.com/')
    expect(defaultUrl(undefined)).toBe('')
  })

  it('toggles list membership', () => {
    expect(toggle(['a', 'b'], 'a')).toEqual(['b'])
    expect(toggle(['a'], 'c')).toEqual(['a', 'c'])
  })

  it('parses header lines and skips malformed ones', () => {
    expect(parseHeaders('Authorization: Bearer x\nbad line\n: empty\nX-A:  1 ')).toEqual({ Authorization: 'Bearer x', 'X-A': '1' })
  })

  it('reads integers with a fallback', () => {
    expect(toInt('12', 3)).toBe(12)
    expect(toInt('abc', 3)).toBe(3)
  })
})
