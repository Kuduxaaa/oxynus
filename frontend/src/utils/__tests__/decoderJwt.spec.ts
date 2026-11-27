import { describe, expect, it } from 'vitest'
import { base64Encode } from '../decoder/base'
import { utf8 } from '../decoder/bytes'
import { duration, expiry, headerNotes, parseToken } from '../decoder/jwt'

const part = (value: unknown): string => base64Encode(utf8(JSON.stringify(value)), true)
const token = (header: unknown, payload: unknown, signature = 'c2lnbmF0dXJl'): string => `${part(header)}.${part(payload)}.${signature}`

describe('parseToken', () => {
  it('parses a JWS, accepting a Bearer prefix', () => {
    const parsed = parseToken(`Bearer ${token({ alg: 'HS256', typ: 'JWT' }, { sub: '42', exp: 2000 })}`)

    expect(parsed.kind).toBe('jws')
    expect(parsed.header).toEqual({ alg: 'HS256', typ: 'JWT' })
    expect(parsed.kind === 'jws' && parsed.payload).toEqual({ sub: '42', exp: 2000 })
    expect(parsed.kind === 'jws' && parsed.signature).toBe('c2lnbmF0dXJl')
  })

  it('reads only the header of a JWE', () => {
    const parsed = parseToken(`${part({ alg: 'RSA-OAEP', enc: 'A256GCM' })}.a.b.c.d`)

    expect(parsed.kind).toBe('jwe')
    expect(parsed.header).toEqual({ alg: 'RSA-OAEP', enc: 'A256GCM' })
  })

  it('explains malformed tokens', () => {
    expect(() => parseToken('a.b')).toThrow(/three/)
    expect(() => parseToken('!!.e30.x')).toThrow(/header is not Base64url/)
    expect(() => parseToken(`${base64Encode(utf8('nope'), true)}.e30.x`)).toThrow(/header is not JSON/)
    expect(() => parseToken(`${part([1])}.e30.x`)).toThrow(/JSON object/)
  })
})

describe('expiry', () => {
  it('reports valid, expired, not yet valid and no expiry', () => {
    expect(expiry({ exp: 2000 }, 1000)).toEqual({ state: 'valid', seconds: 1000 })
    expect(expiry({ exp: 2000 }, 2500)).toEqual({ state: 'expired', seconds: 500 })
    expect(expiry({ exp: 2000, nbf: 1500 }, 1000)).toEqual({ state: 'not-yet', seconds: 500 })
    expect(expiry({ sub: 'x' }, 1000)).toEqual({ state: 'no-expiry', seconds: null })
    expect(expiry('not an object', 1000).state).toBe('no-expiry')
  })
})

describe('headerNotes', () => {
  it('warns about alg none, notes HS* and key references', () => {
    expect(headerNotes({ alg: 'none' })[0]!.level).toBe('danger')
    expect(headerNotes({ alg: 'HS512' })[0]!.text).toMatch(/never guesses/)
    expect(headerNotes({ alg: 'RS256', jku: 'https://x', kid: '1' }).map((note) => note.text)).toEqual([
      '"kid" is shown as data; Phantom never fetches it.',
      '"jku" is shown as data; Phantom never fetches it.',
    ])
  })
})

describe('duration', () => {
  it('formats compactly', () => {
    expect(duration(45)).toBe('45s')
    expect(duration(723)).toBe('12m 3s')
    expect(duration(19200)).toBe('5h 20m')
    expect(duration(273600)).toBe('3d 4h')
    expect(duration(-5)).toBe('0s')
  })
})
