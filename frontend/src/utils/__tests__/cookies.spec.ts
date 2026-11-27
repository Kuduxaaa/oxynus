import { describe, expect, it } from 'vitest'
import { exchangeCookies, sentCookies, setCookies } from '@/utils/cookies'

describe('cookies', () => {
  it('splits every sent cookie header into pairs', () => {
    const headers: [string, string][] = [
      ['Cookie', 'session=abc; theme=dark'],
      ['cookie', 'flag'],
      ['Accept', '*/*'],
    ]

    expect(sentCookies(headers)).toEqual([
      { name: 'session', value: 'abc',  domain: '—', flags: 'sent' },
      { name: 'theme',   value: 'dark', domain: '—', flags: 'sent' },
      { name: 'flag',    value: '',     domain: '—', flags: 'sent' },
    ])
  })

  it('keeps equals signs inside a value', () => {
    expect(sentCookies([['Cookie', 'token=a=b==']])[0]?.value).toBe('a=b==')
  })

  it('skips empty pairs', () => {
    expect(sentCookies([['Cookie', 'a=1;; ;']])).toHaveLength(1)
  })

  it('reads domain and valueless flags from set-cookie', () => {
    const headers: [string, string][] = [['Set-Cookie', 'id=42; Path=/; Domain=example.com; HttpOnly; Secure']]

    expect(setCookies(headers)).toEqual([{ name: 'id', value: '42', domain: 'example.com', flags: 'HttpOnly Secure' }])
  })

  it('falls back to a dash and "set" without attributes', () => {
    expect(setCookies([['set-cookie', 'id=42']])).toEqual([{ name: 'id', value: '42', domain: '—', flags: 'set' }])
  })

  it('lists sent cookies before set cookies', () => {
    const all = exchangeCookies([['Cookie', 'a=1']], [['Set-Cookie', 'b=2']])

    expect(all.map((cookie) => cookie.name)).toEqual(['a', 'b'])
  })

  it('returns nothing without cookie headers', () => {
    expect(exchangeCookies([['Host', 'example.com']], [])).toEqual([])
  })
})
