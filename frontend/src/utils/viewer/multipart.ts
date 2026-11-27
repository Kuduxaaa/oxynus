/**
 * Parts of a `multipart/*` body for the Multipart view.
 *
 * Parsing is read-only over the shown body text: each part's headers,
 * form name, file name, content type, size and a short preview (masked
 * like everything else unless revealed). The captured body is never
 * changed. Pure, unit tested.
 */

import { maskText, splitHeader } from '@/utils/secrets'

export const PREVIEW_CHARS = 240
export const MAX_PARTS = 200

export interface MultipartPart {
  index:       number
  headers:     { name: string; value: string }[]
  name:        string | null
  filename:    string | null
  contentType: string | null
  size:        number
  preview:     string
  clipped:     boolean
}

/**
 * The boundary from a multipart content type, or null.
 */
export function boundaryOf(contentType: string): string | null {
  if (!/^multipart\//i.test(contentType.trim())) {
    return null
  }

  const match = /boundary=(?:"([^"]+)"|([^;\s]+))/i.exec(contentType)

  return match ? (match[1] ?? match[2] ?? null) : null
}

function dispositionField(value: string, field: string): string | null {
  const match = new RegExp(`${field}="([^"]*)"|${field}=([^;\\s]+)`, 'i').exec(value)

  return match ? (match[1] ?? match[2] ?? null) : null
}

/**
 * Split a multipart body into parts. Returns an empty list when the
 * boundary is not found.
 */
export function parseMultipart(body: string, boundary: string, reveal: boolean): MultipartPart[] {
  const delimiter = `--${boundary}`
  const chunks = body.split(delimiter)
  const parts: MultipartPart[] = []

  for (const chunk of chunks.slice(1)) {
    if (chunk.startsWith('--') || parts.length >= MAX_PARTS) {
      break
    }

    const content = chunk.replace(/^\r?\n/, '').replace(/\r?\n$/, '')
    const split = /\r?\n\r?\n/.exec(content)
    const headText = split ? content.slice(0, split.index) : content
    const data = split ? content.slice(split.index + split[0].length) : ''

    const headers = headText
      .split(/\r?\n/)
      .map((line) => splitHeader(line))
      .filter((header): header is { name: string; value: string } => header !== null)
      .map((header) => ({
        name:  header.name,
        value: reveal ? header.value : maskText(`${header.name}: ${header.value}`).slice(header.name.length + 2),
      }))

    const disposition = headers.find((header) => header.name.toLowerCase() === 'content-disposition')?.value ?? ''
    const type = headers.find((header) => header.name.toLowerCase() === 'content-type')?.value ?? null
    const preview = data.slice(0, PREVIEW_CHARS)

    parts.push({
      index:       parts.length,
      headers,
      name:        dispositionField(disposition, 'name'),
      filename:    dispositionField(disposition, 'filename'),
      contentType: type,
      size:        new TextEncoder().encode(data).length,
      preview:     reveal ? preview : maskText(preview),
      clipped:     data.length > PREVIEW_CHARS,
    })
  }

  return parts
}
