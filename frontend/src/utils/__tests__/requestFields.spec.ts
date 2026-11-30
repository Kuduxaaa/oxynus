import { describe, expect, it } from 'vitest'
import { fieldsProblem, readFields, writeFields, type RequestFields } from '../requestFields'

const RAW = 'POST /api/search?q=a+b&page=2&flag&enc=%2Fx HTTP/1.1\r\nHost: app.test\r\nContent-Type: application/json\r\n\r\n{"q": "a\r\nb"}'

function fields(raw = RAW): RequestFields {
  const result = readFields(raw)

  if (!result.fields) throw new Error(result.error)

  return result.fields
}

describe('request fields', () => {
  it('reads the request line, decoded query and headers', () => {
    const read = fields()

    expect(read.method).toBe('POST')
    expect(read.path).toBe('/api/search')
    expect(read.query.map(({ name, value }) => [name, value])).toEqual([['q', 'a b'], ['page', '2'], ['flag', ''], ['enc', '/x']])
    expect(read.headers).toEqual([['Host', 'app.test'], ['Content-Type', 'application/json']])
  })

  it('writes back byte for byte when nothing changed', () => {
    expect(writeFields(RAW, fields())).toBe(RAW)
  })

  it('encodes only edited parameters and keeps the body and CRLF', () => {
    const edited = fields()

    edited.query[1] = { ...edited.query[1]!, value: '3 & 4' }
    edited.query.push({ name: 'new', value: 'é' })
    edited.headers.push(['X-Test', 'yes'])

    const written = writeFields(RAW, edited)

    expect(written.split('\r\n')[0]).toBe('POST /api/search?q=a+b&page=3%20%26%204&flag&enc=%2Fx&new=%C3%A9 HTTP/1.1')
    expect(written).toContain('\r\nX-Test: yes\r\n\r\n')
    expect(written.endsWith('{"q": "a\r\nb"}')).toBe(true)
  })

  it('keeps LF heads as LF', () => {
    const raw = 'GET /x HTTP/1.1\nHost: a.test\n\n'

    expect(writeFields(raw, { ...fields(raw), path: '/y' })).toBe('GET /y HTTP/1.1\nHost: a.test\n\n')
  })

  it('refuses edits that would inject headers or split the request', () => {
    const read = fields()

    expect(fieldsProblem({ ...read, headers: [['X-A', 'one\r\nX-B: two']] })).toMatch(/line breaks/)
    expect(fieldsProblem({ ...read, headers: [['Bad Name', 'x']] })).toMatch(/header name/)
    expect(fieldsProblem({ ...read, path: '/a b' })).toMatch(/spaces/)
    expect(fieldsProblem({ ...read, method: 'GET /' })).toMatch(/method/)
    expect(() => writeFields(RAW, { ...read, headers: [['X', 'a\nb']] })).toThrow()
  })

  it('reports requests it cannot read as fields', () => {
    expect(readFields('not a request').error).toMatch(/first line/)
    expect(readFields('GET / HTTP/1.1\r\nno colon here\r\n\r\n').error).toMatch(/Line 2/)
  })
})
