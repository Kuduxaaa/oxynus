import { describe, expect, it } from 'vitest'
import { alignBytes } from '../byteAlign'

const bytes = (text: string) => new TextEncoder().encode(text)

describe('byte alignment', () => {
  it('aligns equal, inserted and removed bytes', () => {
    const result = alignBytes(bytes('GET /a HTTP/1.1'), bytes('GET /ab HTTP/1.1'))

    expect(result.aligned).toBe(true)
    expect(result.left.length).toBe(16)
    expect([...result.left].filter((index) => index < 0)).toHaveLength(1)
    expect([...result.right].every((index, slot) => index === slot)).toBe(true)
  })

  it('handles empty sides', () => {
    expect([...alignBytes(bytes(''), bytes('ab')).left]).toEqual([-1, -1])
    expect(alignBytes(bytes(''), bytes('')).left.length).toBe(0)
  })

  it('falls back to positions when the sides differ too much, quickly', () => {
    const a = new Uint8Array(1 << 20).map((_, index) => index % 251)
    const b = new Uint8Array(1 << 20).map((_, index) => (index * 7) % 253)
    const started = performance.now()
    const result = alignBytes(a, b)

    expect(result.aligned).toBe(false)
    expect(result.left.length).toBe(1 << 20)
    expect(performance.now() - started).toBeLessThan(3000)
  })
})
