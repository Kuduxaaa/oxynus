/**
 * The metadata line under the viewer toolbar: content type, size, the
 * decoding pipeline (`gzip → 12.4 KB decoded from 3.1 KB`), and flags for
 * truncated or binary bodies. Pure, unit tested.
 */

import type { MessageBody } from '@/api/types'
import { formatBytes as formatSize } from '@/i18n/format'

export interface BodyMeta {
  contentType: string
  size:        string
  pipeline:    string | null
  flags:       string[]
}

/**
 * Human byte size: "312 B", "12.4 KB", "3.1 MB".
 */
export function formatBytes(size: number): string {
  return formatSize(size)
}

/**
 * Describe a body. `shownBytes` is the length of the bytes the viewer
 * holds (the decoded copy when the backend decoded it).
 */
export function bodyMeta(body: MessageBody | null, contentType: string, shownBytes: number): BodyMeta | null {
  if (!body) {
    return null
  }

  const flags: string[] = []
  const coding = body.content_encoding?.trim() || null

  let pipeline: string | null = null

  if (coding && body.decoded) {
    pipeline = `${coding} → ${formatBytes(shownBytes)} decoded from ${formatBytes(body.size)}`
  } else if (coding) {
    pipeline = `${coding} · shown as stored, not decoded`
  }

  if (body.truncated) {
    flags.push('truncated at capture')
  }

  if (body.decoded_truncated) {
    flags.push('decoded copy cut short')
  }

  if (body.encoding === 'base64' || body.kind === 'binary') {
    flags.push('binary')
  }

  return {
    contentType: contentType || 'unknown type',
    size:        formatBytes(body.size),
    pipeline,
    flags,
  }
}
