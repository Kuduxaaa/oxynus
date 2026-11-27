/**
 * Building blocks for showing and exporting captured exchanges: the raw
 * request/response heads, the request target, and a cURL command.
 * Shared by the proxy detail, the history context menu and the repeater.
 */

import type { FlowDetail, HeaderPair } from '@/api/types'

/**
 * Protocol version as written on the wire, defaulting to HTTP/1.1.
 */
export function wireVersion(version: string | null | undefined): string {
  if (!version) {
    return 'HTTP/1.1'
  }

  return version.toUpperCase().startsWith('HTTP') ? version : `HTTP/${version}`
}

/**
 * Origin-form request target: path plus query string.
 */
export function requestTarget(flow: Pick<FlowDetail, 'path' | 'query'>): string {
  return flow.query ? `${flow.path}?${flow.query}` : flow.path
}

function headerBlock(headers: HeaderPair[]): string {
  return headers.map(([name, value]) => `${name}: ${value}`).join('\n')
}

/**
 * Request line and headers, without the body.
 */
export function requestHead(flow: FlowDetail): string {
  const line = `${flow.method} ${requestTarget(flow)} ${wireVersion(flow.http_version)}`
  const headers = headerBlock(flow.request_headers)

  return headers ? `${line}\n${headers}` : line
}

/**
 * Status line and headers, without the body; empty when there was no
 * response.
 */
export function responseHead(flow: FlowDetail): string {
  if (flow.status_code === null) {
    return ''
  }

  const line = `${wireVersion(flow.http_version)} ${flow.status_code}`
  const headers = headerBlock(flow.response_headers)

  return headers ? `${line}\n${headers}` : line
}

function shellQuote(value: string): string {
  return `'${value.replace(/'/g, `'\\''`)}'`
}

/**
 * The request as a cURL command. Binary bodies cannot be pasted into a
 * shell, so they are left out and `binary` says so.
 */
export function curlCommand(flow: FlowDetail): { command: string; binary: boolean } {
  const parts = [`curl -X ${flow.method} ${shellQuote(flow.url)}`]

  for (const [name, value] of flow.request_headers) {
    if (name.toLowerCase() !== 'content-length') {
      parts.push(`-H ${shellQuote(`${name}: ${value}`)}`)
    }
  }

  const body = flow.request_body
  const binary = body?.encoding === 'base64'

  if (body && body.size > 0 && !binary) {
    parts.push(`--data-raw ${shellQuote(body.content)}`)
  }

  return { command: parts.join(' \\\n  '), binary: Boolean(binary) }
}
