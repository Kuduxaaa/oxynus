/**
 * Headers and parameters of a message as table rows, masked.
 *
 * Header values use the shared header masking (scheme kept, cookie names
 * kept). Parameters come from the query string, a form body, or the top
 * level of a JSON object body; a value is masked whole when its name is
 * sensitive and otherwise has token formats masked inside it. Revealing
 * is the caller's choice (`reveal`). Pure, unit tested.
 */

import { isSensitiveName, maskText, placeholder, splitHeader } from '@/utils/secrets'

export interface FieldRow {
  name:   string
  value:  string
  source: 'header' | 'query' | 'form' | 'json'
  masked: boolean
}

/**
 * The header lines of a message head (the first line, the request or
 * status line, is skipped).
 */
export function headerRows(head: string, reveal: boolean): FieldRow[] {
  const rows: FieldRow[] = []

  for (const line of head.split(/\r?\n/).slice(1)) {
    const header = splitHeader(line)

    if (!header) {
      continue
    }

    const shown = reveal ? header.value : maskText(`${header.name}: ${header.value}`).slice(header.name.length + 2)

    rows.push({ name: header.name, value: shown, source: 'header', masked: shown !== header.value })
  }

  return rows
}

function decode(value: string): string {
  try {
    return decodeURIComponent(value.replace(/\+/g, ' '))
  } catch {
    return value
  }
}

function paramRow(name: string, value: string, source: FieldRow['source'], reveal: boolean): FieldRow {
  if (reveal) {
    return { name, value, source, masked: false }
  }

  if (isSensitiveName(name) && value) {
    return { name, value: placeholder(value, 'parameter'), source, masked: true }
  }

  const shown = maskText(value)

  return { name, value: shown, source, masked: shown !== value }
}

function pairs(text: string, source: FieldRow['source'], reveal: boolean): FieldRow[] {
  return text
    .split('&')
    .filter(Boolean)
    .map((pair) => {
      const at = pair.indexOf('=')
      const name = decode(at >= 0 ? pair.slice(0, at) : pair)
      const value = at >= 0 ? decode(pair.slice(at + 1)) : ''

      return paramRow(name, value, source, reveal)
    })
}

/**
 * The request target's query string, from a request line like
 * `GET /path?a=1 HTTP/1.1` or an absolute URL.
 */
export function queryOf(head: string): string {
  const target = head.split(/\r?\n/, 1)[0]?.split(' ')[1] ?? ''
  const at = target.indexOf('?')

  return at >= 0 ? target.slice(at + 1).split('#')[0] ?? '' : ''
}

function jsonRows(text: string, reveal: boolean): FieldRow[] {
  try {
    const value: unknown = JSON.parse(text)

    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      return []
    }

    return Object.entries(value as Record<string, unknown>).map(([name, field]) =>
      paramRow(name, typeof field === 'string' ? field : JSON.stringify(field), 'json', reveal),
    )
  } catch {
    return []
  }
}

/**
 * Query, form and top-level JSON parameters of a message.
 */
export function paramRows(head: string, body: string, contentType: string, reveal: boolean): FieldRow[] {
  const rows = pairs(queryOf(head), 'query', reveal)

  if (contentType.includes('application/x-www-form-urlencoded')) {
    rows.push(...pairs(body.trim(), 'form', reveal))
  } else if (contentType.includes('json')) {
    rows.push(...jsonRows(body, reveal))
  }

  return rows
}
