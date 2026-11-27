/**
 * Pure helpers behind the Repeater: turning a tab's raw HTTP text into a
 * replay request, the label shown on a tab, and loading a captured flow
 * back into raw text.
 */

import type { FlowDetail, ReplayInput } from '@/api/types'
import { parseRawRequest, wireVersion } from '@/utils/httpMessage'

export interface RepeaterTab {
  id:       number
  name:     string | null
  scheme:   string
  raw:      string
  note:     string | null
  response: FlowDetail | null
  error:    string | null
  sending:  boolean
}

export interface Parsed {
  input: ReplayInput | null
  error: string | null
}

export interface TabInfo {
  method: string
  path:   string
  host:   string
}

export interface LoadedFlow {
  raw:  string
  note: string | null
}

export const NEW_REQUEST = ['GET https://example.com/ HTTP/1.1', 'User-Agent: Phantom', 'Accept: */*', '', ''].join('\n')

/**
 * Parse raw HTTP text into a replay request. A relative target is
 * resolved with `scheme` and the Host header; Content-Length is dropped
 * because the backend recomputes it.
 */
export function parseRepeaterRequest(raw: string, scheme: string): Parsed {
  const { value, error } = parseRawRequest(raw)

  if (!value) {
    return { input: null, error }
  }

  let url = value.target

  if (!/^https?:\/\//i.test(url)) {
    const host = value.headers.find(([key]) => key.toLowerCase() === 'host')?.[1]

    if (!host) {
      return { input: null, error: 'Use an absolute URL or add a Host header' }
    }

    url = `${scheme}://${host}${url.startsWith('/') ? '' : '/'}${url}`
  }

  return {
    input: {
      method:  value.method,
      url,
      headers: value.headers.filter(([key]) => key.toLowerCase() !== 'content-length'),
      body:    value.body === '' ? null : value.body,
    },
    error: null,
  }
}

/**
 * Method, path and host shown on a tab.
 */
export function tabInfo(tab: RepeaterTab): TabInfo {
  const input = parseRepeaterRequest(tab.raw, tab.scheme).input

  if (!input) {
    return { method: '—', path: 'New request', host: '' }
  }

  try {
    const url = new URL(input.url)

    return { method: input.method, path: `${url.pathname}${url.search}` || '/', host: url.host }
  } catch {
    return { method: input.method, path: input.url, host: '' }
  }
}

/**
 * Status dot class of a tab: `is-err` on failure, `is-<class digit>` once
 * a response arrived, nothing before.
 */
export function tabStatusClass(tab: RepeaterTab): string {
  if (tab.error || tab.response?.error) {
    return 'is-err'
  }

  const code = tab.response?.status_code

  return code ? `is-${String(code)[0]}` : ''
}

/**
 * Raw HTTP text of a captured flow, with a note when its body could not
 * be loaded in full.
 */
export function flowToRaw(flow: FlowDetail): LoadedFlow {
  const lines = [`${flow.method} ${flow.url} ${wireVersion(flow.http_version)}`]

  for (const [key, value] of flow.request_headers) {
    lines.push(`${key}: ${value}`)
  }

  const body = flow.request_body

  let note: string | null = null
  let text = ''

  if (body && body.size > 0) {
    if (body.encoding === 'base64') {
      note = 'The captured body is binary and was not loaded.'
    } else {
      text = body.content
      note = body.truncated ? 'The captured body was truncated; only the stored part is loaded.' : null
    }
  }

  return { raw: `${lines.join('\n')}\n\n${text}`, note }
}
