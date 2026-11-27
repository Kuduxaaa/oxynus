import { describe, expect, it } from 'vitest'
import { bodyMeta, formatBytes } from '../viewer/bodyMeta'
import { headerRows, paramRows, queryOf } from '../viewer/fields'
import { boundaryOf, parseMultipart } from '../viewer/multipart'

const HEAD = [
  'POST /login?next=%2Fhome&token=abc123 HTTP/1.1',
  'Host: app.test',
  'Authorization: Bearer topsecretvalue',
  'Cookie: sid=s3cr3t; theme=dark',
  'Content-Type: application/x-www-form-urlencoded',
].join('\r\n')

describe('headerRows', () => {
  it('lists headers and masks credentials unless revealed (masking regression)', () => {
    const rows = headerRows(HEAD, false)

    expect(rows.map((row) => row.name)).toEqual(['Host', 'Authorization', 'Cookie', 'Content-Type'])
    expect(rows[1]!.value).toMatch(/^Bearer •+ \(Bearer/)
    expect(rows[1]!.value).not.toContain('topsecretvalue')
    expect(rows[2]!.value).toContain('theme=')
    expect(rows[2]!.value).not.toContain('s3cr3t')
    expect(rows[1]!.masked).toBe(true)
    expect(headerRows(HEAD, true)[1]!.value).toBe('Bearer topsecretvalue')
  })
})

describe('paramRows', () => {
  it('reads the query string', () => {
    expect(queryOf(HEAD)).toBe('next=%2Fhome&token=abc123')
  })

  it('lists query and form parameters with sensitive names masked whole', () => {
    const rows = paramRows(HEAD, 'user=alice&password=hunter2', 'application/x-www-form-urlencoded', false)

    expect(rows.map((row) => [row.source, row.name])).toEqual([['query', 'next'], ['query', 'token'], ['form', 'user'], ['form', 'password']])
    expect(rows[0]!.value).toBe('/home')
    expect(rows[1]!.value).not.toContain('abc123')
    expect(rows[3]!.value).not.toContain('hunter2')
    expect(rows[3]!.masked).toBe(true)
  })

  it('lists top-level JSON fields and keeps nested values as JSON', () => {
    const rows = paramRows('POST /api HTTP/1.1', '{"name":"bob","api_key":"k-123","opts":{"a":1}}', 'application/json', false)

    expect(rows.map((row) => row.name)).toEqual(['name', 'api_key', 'opts'])
    expect(rows[1]!.value).not.toContain('k-123')
    expect(rows[2]!.value).toBe('{"a":1}')
    expect(paramRows('POST /api HTTP/1.1', '[1,2]', 'application/json', false)).toEqual([])
  })
})

describe('multipart', () => {
  const type = 'multipart/form-data; boundary="----b1"'
  const body = [
    '------b1',
    'Content-Disposition: form-data; name="title"',
    '',
    'Hello',
    '------b1',
    'Content-Disposition: form-data; name="file"; filename="a.txt"',
    'Content-Type: text/plain',
    '',
    'api_key=sk-proj-abcdefghijklmnopqrstuvwxyz123456',
    '------b1--',
  ].join('\r\n')

  it('reads the boundary', () => {
    expect(boundaryOf(type)).toBe('----b1')
    expect(boundaryOf('application/json')).toBeNull()
  })

  it('parses parts with names, files, types, sizes and masked previews', () => {
    const parts = parseMultipart(body, '----b1', false)

    expect(parts).toHaveLength(2)
    expect(parts[0]).toMatchObject({ name: 'title', filename: null, size: 5, preview: 'Hello' })
    expect(parts[1]).toMatchObject({ name: 'file', filename: 'a.txt', contentType: 'text/plain' })
    expect(parts[1]!.preview).not.toContain('sk-proj-')
    expect(parseMultipart(body, '----b1', true)[1]!.preview).toContain('sk-proj-')
  })
})

describe('bodyMeta', () => {
  it('describes size, decoding pipeline and flags', () => {
    const meta = bodyMeta(
      { encoding: 'utf-8', content: '', size: 3174, truncated: true, content_encoding: 'gzip', decoded: true, kind: 'text' },
      'application/json',
      12698,
    )

    expect(meta).toEqual({
      contentType: 'application/json',
      size:        '3.1 KB',
      pipeline:    'gzip → 12.4 KB decoded from 3.1 KB',
      flags:       ['truncated at capture'],
    })
    expect(bodyMeta(null, '', 0)).toBeNull()
    expect(formatBytes(5 * 1048576)).toBe('5.0 MB')
  })

  it('flags binary bodies and undecoded codings', () => {
    const meta = bodyMeta({ encoding: 'base64', content: '', size: 10, truncated: false, content_encoding: 'br', decoded: false }, '', 10)

    expect(meta?.flags).toEqual(['binary'])
    expect(meta?.pipeline).toBe('br · shown as stored, not decoded')
    expect(meta?.contentType).toBe('unknown type')
  })
})
