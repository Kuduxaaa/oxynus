import { describe, expect, it } from 'vitest'
import { flowToRaw, NEW_REQUEST, parseRepeaterRequest, tabInfo, tabStatusClass, type RepeaterTab } from '../repeater'
import type { FlowDetail } from '@/api/types'

function tab(overrides: Partial<RepeaterTab> = {}): RepeaterTab {
  return { id: 1, name: null, scheme: 'https', raw: NEW_REQUEST, note: null, response: null, error: null, sending: false, ...overrides }
}

const flow = {
  method: 'POST', scheme: 'https', url: 'https://api.example.com/login', http_version: '1.1',
  request_headers: [['Host', 'api.example.com'], ['Content-Type', 'application/json']],
  request_body: { encoding: 'utf-8', content: '{"a":"b"}', size: 9, truncated: false },
} as unknown as FlowDetail

describe('parseRepeaterRequest', () => {
  it('keeps an absolute URL and drops Content-Length', () => {
    const { input, error } = parseRepeaterRequest('POST https://a.test/x HTTP/1.1\nContent-Length: 3\nX-A: 1\n\nabc', 'https')

    expect(error).toBeNull()
    expect(input?.url).toBe('https://a.test/x')
    expect(input?.headers).toEqual([['X-A', '1']])
    expect(input?.body).toBe('abc')
  })

  it('resolves a relative target with the scheme and Host header', () => {
    expect(parseRepeaterRequest('GET /p?q=1 HTTP/1.1\nHost: b.test\n\n', 'http').input?.url).toBe('http://b.test/p?q=1')
    expect(parseRepeaterRequest('GET p HTTP/1.1\nHost: b.test\n\n', 'https').input?.url).toBe('https://b.test/p')
  })

  it('rejects a relative target without a Host header', () => {
    expect(parseRepeaterRequest('GET /p HTTP/1.1\n\n', 'https')).toEqual({ input: null, error: 'Use an absolute URL or add a Host header' })
  })

  it('sends an empty body as null', () => {
    expect(parseRepeaterRequest(NEW_REQUEST, 'https').input?.body).toBeNull()
  })
})

describe('tabInfo', () => {
  it('shows method, path and host', () => {
    expect(tabInfo(tab())).toEqual({ method: 'GET', path: '/', host: 'example.com' })
  })

  it('falls back for an unparsable request', () => {
    expect(tabInfo(tab({ raw: '' }))).toEqual({ method: '—', path: 'New request', host: '' })
  })
})

describe('tabStatusClass', () => {
  it('reflects errors and the status class', () => {
    expect(tabStatusClass(tab())).toBe('')
    expect(tabStatusClass(tab({ error: 'x' }))).toBe('is-err')
    expect(tabStatusClass(tab({ response: { status_code: 404, error: null } as unknown as FlowDetail }))).toBe('is-4')
  })
})

describe('flowToRaw', () => {
  it('writes the request line, headers and body', () => {
    expect(flowToRaw(flow)).toEqual({
      raw:  'POST https://api.example.com/login HTTP/1.1\nHost: api.example.com\nContent-Type: application/json\n\n{"a":"b"}',
      note: null,
    })
  })

  it('leaves out a binary body with a note', () => {
    const binary = { ...flow, request_body: { encoding: 'base64', content: 'AA==', size: 1, truncated: false } } as FlowDetail

    expect(flowToRaw(binary).note).toBe('The captured body is binary and was not loaded.')
    expect(flowToRaw(binary).raw.endsWith('\n\n')).toBe(true)
  })
})
