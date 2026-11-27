/**
 * Pure helpers for the payload library: separators and their escapes,
 * export links, list selection and the masked-text guard.
 *
 * Separator rules mirror `backend/app/core/payloads/separators.py`; the
 * backend remains the authority and reports anything these miss.
 */

import { API_BASE } from '@/api/http'
import type { PayloadFormat, PayloadSeparator, PayloadSelection } from '@/api/payloadTypes'

export const SEPARATORS: { value: PayloadSeparator; label: string; hint: string }[] = [
  { value: 'newline',   label: 'New line',  hint: '\\n (CRLF accepted)' },
  { value: 'comma',     label: 'Comma',     hint: ',' },
  { value: 'semicolon', label: 'Semicolon', hint: ';' },
  { value: 'tab',       label: 'Tab',       hint: '\\t' },
  { value: 'null',      label: 'Null byte', hint: '\\0' },
  { value: 'custom',    label: 'Custom',    hint: 'escapes \\n \\r \\t \\0 \\\\ \\xHH \\uHHHH' },
]

export const SOURCE_LABELS: Record<string, string> = {
  manual:    'Manual',
  clipboard: 'Clipboard',
  import:    'Import',
  flow:      'Captured',
}

const ESCAPE = /\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|[nrt0\\])/g
const MASKED = /•{8} \([^)]+, [\d,]+ chars\)/

/**
 * Decode a custom delimiter written with escapes, or explain why it is
 * invalid.
 */
export function decodeDelimiter(raw: string): { value: string } | { error: string } {
  if (!raw) {
    return { error: 'Enter a delimiter' }
  }

  if (raw.length > 64) {
    return { error: 'At most 64 characters' }
  }

  const stray = raw.replace(ESCAPE, '').indexOf('\\')

  if (stray >= 0) {
    return { error: 'Unknown escape: use \\n \\r \\t \\0 \\\\ \\xHH or \\uHHHH' }
  }

  const value = raw.replace(ESCAPE, (_match, code: string) => {
    if (code.startsWith('x') || code.startsWith('u')) {
      return String.fromCharCode(parseInt(code.slice(1), 16))
    }

    return { n: '\n', r: '\r', t: '\t', '0': '\0', '\\': '\\' }[code] ?? code
  })

  return { value }
}

/**
 * Download link of a collection export, through the vault tree.
 */
export function exportUrl(
  vaultId:      number,
  collectionId: number,
  format:       PayloadFormat,
  separator:    PayloadSeparator = 'newline',
  delimiter:    string | null    = null,
): string {
  const params = new URLSearchParams({ format })

  if (format !== 'json') {
    params.set('separator', separator)
  }

  if (separator === 'custom' && delimiter) {
    params.set('delimiter', delimiter)
  }

  const path = `${API_BASE}/vaults/${vaultId}/payloads/collections/${collectionId}/export`

  return `${path}?${params.toString()}`
}

/**
 * Indices selected by a click: a plain click selects one, Ctrl/Cmd
 * toggles one, Shift extends from the anchor.
 */
export function nextSelection(
  current: Set<number>,
  index:   number,
  anchor:  number | null,
  mode:    'single' | 'toggle' | 'range',
): Set<number> {
  if (mode === 'toggle') {
    const next = new Set(current)

    if (next.has(index)) {
      next.delete(index)
    } else {
      next.add(index)
    }

    return next
  }

  if (mode === 'range' && anchor !== null) {
    const next = new Set(current)

    for (let i = Math.min(anchor, index); i <= Math.max(anchor, index); i += 1) {
      next.add(i)
    }

    return next
  }

  return new Set([index])
}

/**
 * Compress selected indices into the backend's zero-based, end-exclusive
 * ranges; `all` when every item is selected.
 */
export function toSelection(indices: Iterable<number>, total: number): PayloadSelection {
  const sorted = [...new Set(indices)].sort((a, b) => a - b)

  if (total > 0 && sorted.length === total) {
    return { all: true }
  }

  const ranges: { start: number; end: number }[] = []

  for (const index of sorted) {
    const last = ranges[ranges.length - 1]

    if (last && last.end === index) {
      last.end = index + 1
    } else {
      ranges.push({ start: index, end: index + 1 })
    }
  }

  return { ranges }
}

/**
 * Whether text still contains a masked-secret placeholder, which must
 * never be stored as a payload.
 */
export function hasMaskedSecret(text: string): boolean {
  return MASKED.test(text)
}

/**
 * Human-readable byte size.
 */
export function formatSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }

  return bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(1)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/**
 * A file's bytes as base64, for imports whose encoding the backend
 * detects.
 */
export async function fileToBase64(file: File): Promise<string> {
  const bytes = new Uint8Array(await file.arrayBuffer())

  let binary = ''

  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  }

  return btoa(binary)
}

/**
 * The CSV column to import: blank means the first column, digits are a
 * one-based column number typed by the user (sent zero-based), anything
 * else is a header name, which needs the header row.
 */
export function csvColumnValue(input: string, header: boolean): number | string | null {
  const value = input.trim()

  if (!value) {
    return null
  }

  if (/^\d+$/.test(value)) {
    return Math.max(0, Number(value) - 1)
  }

  return header ? value : null
}

/**
 * Encodings offered for file imports; `auto` lets the backend detect it.
 */
export const ENCODINGS: { value: string; label: string }[] = [
  { value: 'auto',         label: 'Detect' },
  { value: 'utf-8',        label: 'UTF-8' },
  { value: 'utf-16',       label: 'UTF-16' },
  { value: 'latin-1',      label: 'Latin-1' },
  { value: 'windows-1252', label: 'Windows-1252' },
]
