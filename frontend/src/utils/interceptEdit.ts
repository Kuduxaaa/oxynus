/**
 * Pure helpers for editing intercepted messages: render a held item as raw
 * text, and turn the user's edited text back into the minimal edit the
 * backend expects. Kept free of stores and the network so they can be
 * tested in isolation.
 */

import type { InterceptEdit, InterceptItemDetail } from '@/api/types'
import { parseRawRequest, parseRawResponse, wireVersion } from './httpMessage'

/**
 * Raw editable text of a held message: start line, headers and, when the
 * body can be edited and is text, the body.
 */
export function itemRaw(item: InterceptItemDetail): string {
  const head =
    item.direction === 'request'
      ? `${item.method} ${item.url} ${wireVersion(item.http_version)}`
      : `${wireVersion(item.http_version)} ${item.status_code ?? ''} ${item.reason ?? ''}`.trimEnd()

  const headers = item.headers.map(([name, value]) => `${name}: ${value}`).join('\n')
  const body = item.raw_body?.encoding === 'utf-8' ? item.raw_body.content : ''

  return `${head}${headers ? `\n${headers}` : ''}\n\n${body}`
}

/**
 * Whether the body is shown in the editor; binary and oversized bodies
 * are forwarded untouched.
 */
export function bodyInEditor(item: InterceptItemDetail): boolean {
  return item.body_editable && (!item.raw_body || item.raw_body.encoding === 'utf-8')
}

function sameHeaders(a: [string, string][], b: [string, string][]): boolean {
  return a.length === b.length && a.every(([name, value], index) => name === b[index]?.[0] && value === b[index]?.[1])
}

/**
 * Turn edited raw text into the minimal edit for the backend.
 */
export function buildEdit(item: InterceptItemDetail, raw: string): { edit: InterceptEdit | null; error: string | null } {
  const original = item.raw_body?.encoding === 'utf-8' ? item.raw_body.content : ''
  const edit: InterceptEdit = {}

  if (item.direction === 'request') {
    const { value, error } = parseRawRequest(raw)

    if (!value) {
      return { edit: null, error: error ?? 'Write the request line first' }
    }

    if (value.method !== item.method) edit.method = value.method
    if (value.target !== item.url) edit.url = value.target
    if (!sameHeaders(value.headers, item.headers)) edit.headers = value.headers
    if (bodyInEditor(item) && value.body !== original) edit.body = value.body
  } else {
    const { value, error } = parseRawResponse(raw)

    if (!value) {
      return { edit: null, error: error ?? 'Write the status line first' }
    }

    if (value.status !== item.status_code) edit.status_code = value.status
    if (value.reason !== (item.reason ?? '')) edit.reason = value.reason
    if (!sameHeaders(value.headers, item.headers)) edit.headers = value.headers
    if (bodyInEditor(item) && value.body !== original) edit.body = value.body
  }

  if (edit.body !== undefined) {
    edit.body_encoding = 'utf-8'
  }

  return { edit: Object.keys(edit).length ? edit : null, error: null }
}
