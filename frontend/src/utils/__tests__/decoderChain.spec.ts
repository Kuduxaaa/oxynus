import { describe, expect, it } from 'vitest'
import { looseText, utf8 } from '../decoder/bytes'
import { looksLikeRequest, record, redo, runChain, undo, type ChainState } from '../decoder/chain'
import { suggest } from '../decoder/detect'
import { md5 } from '../decoder/md5'
import { OPERATIONS, operation } from '../decoder/operations'

const step = (op: string, key = 1) => ({ key, op: op as never })

describe('md5', () => {
  it('matches RFC 1321 vectors', () => {
    expect(md5(utf8(''))).toBe('d41d8cd98f00b204e9800998ecf8427e')
    expect(md5(utf8('abc'))).toBe('900150983cd24fb0d6963f7d28e17f72')
    expect(md5(utf8('The quick brown fox jumps over the lazy dog'))).toBe('9e107d9d372bb6826bd81d3542a419d6')
    expect(md5(utf8('a'.repeat(1000)))).toBe('cabe45dcc9ae5b66ba86600cca6b8ba8')
  })
})

describe('operations', () => {
  it('hash with WebCrypto', async () => {
    expect(looseText(await operation('sha256').run(utf8('abc')))).toBe('ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
    expect(looseText(await operation('sha1').run(utf8('')))).toBe('da39a3ee5e6b4b0d3255bfef95601890afd80709')
  })

  it('compress and decompress round-trip, and refuse wrong formats', async () => {
    for (const [pack, unpack] of [['gzip', 'gunzip'], ['deflate', 'inflate'], ['deflate-raw', 'inflate-raw']] as const) {
      const packed = await operation(pack).run(utf8('hello hello hello'))

      expect(looseText(await operation(unpack).run(packed))).toBe('hello hello hello')
    }

    await expect(operation('gunzip').run(utf8('plain'))).rejects.toThrow(/Not gzip/)
  })

  it('format and text steps', async () => {
    expect(looseText(await operation('json-pretty').run(utf8('{"a":[1,2]}')))).toBe('{\n  "a": [\n    1,\n    2\n  ]\n}')
    expect(looseText(await operation('json-minify').run(utf8('{ "a" : 1 }')))).toBe('{"a":1}')
    await expect(Promise.resolve().then(() => operation('json-pretty').run(utf8('{nope')))).rejects.toThrow(/Not JSON/)
    expect(looseText(await operation('rot13').run(utf8('Hello')))).toBe('Uryyb')
    expect(looseText(await operation('reverse').run(utf8('ab😀')))).toBe('😀ba')
  })

  it('text steps refuse binary input with a clear message', () => {
    expect(() => operation('upper').run(new Uint8Array([0xff, 0xfe]))).toThrow(/binary/)
  })

  it('every operation runs on empty input without crashing the chain', async () => {
    const results = await Promise.all(OPERATIONS.map((item) => runChain(new Uint8Array(), [step(item.id)])))

    expect(results.every((result) => result.length === 1)).toBe(true)
  })
})

describe('runChain', () => {
  it('feeds each output to the next step', async () => {
    const input = utf8(encodeURIComponent(btoa('{"user":"alice"}')))
    const results = await runChain(input, [step('url-decode', 1), step('base64-decode', 2), step('json-pretty', 3)])

    expect(looseText(results[2]!.output!)).toBe('{\n  "user": "alice"\n}')
  })

  it('stops at the first error and leaves later steps empty', async () => {
    const results = await runChain(utf8('not base64 !'), [step('base64-decode', 1), step('upper', 2)])

    expect(results[0]!.error).toMatch(/Base64/)
    expect(results[1]).toEqual({ output: null, error: null })
  })
})

describe('history', () => {
  it('undoes and redoes chain edits; a new edit clears redo', () => {
    const a: ChainState = { input: 'a', steps: [] }
    const b: ChainState = { input: 'b', steps: [] }
    const c: ChainState = { input: 'c', steps: [] }

    let history = record(record({ past: [], future: [] }, a), b)

    const back = undo(history, c)!

    expect(back.state).toEqual(b)

    const forward = redo(back.history, back.state)!

    expect(forward.state).toEqual(c)

    history = record(back.history, b)

    expect(history.future).toEqual([])
    expect(undo({ past: [], future: [] }, a)).toBeNull()
  })
})

describe('suggest', () => {
  it('suggests steps that would succeed', () => {
    expect(suggest(utf8('a%20b')).map((item) => item.id)).toContain('url-decode')
    expect(suggest(utf8('eyJ1c2VyIjoiYWxpY2UifQ==')).map((item) => item.id)).toContain('base64-decode')
    expect(suggest(utf8('deadbeef')).map((item) => item.id)).toContain('hex-decode')
    expect(suggest(utf8('{"a":1}')).map((item) => item.id)).toContain('json-pretty')
    expect(suggest(new Uint8Array([0x1f, 0x8b, 8])).map((item) => item.id)).toEqual(['gunzip'])
    expect(suggest(utf8('eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2ln')).map((item) => item.id)).toContain('token')
    expect(suggest(utf8('hello world'))).toEqual([])
    expect(suggest(new Uint8Array())).toEqual([])
  })
})

describe('looksLikeRequest', () => {
  it('recognises raw HTTP requests', () => {
    expect(looksLikeRequest('GET /x HTTP/1.1\r\nHost: a\r\n\r\n')).toBe(true)
    expect(looksLikeRequest('hello')).toBe(false)
  })
})
