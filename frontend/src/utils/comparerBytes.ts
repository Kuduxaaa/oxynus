/**
 * Bytes view of a Comparer diff: both messages as hex and ASCII rows of
 * 16 bytes, compared position by position.
 *
 * A message is its start line and kept headers (CRLF line endings, a
 * blank line before the body) followed by the body bytes as captured
 * and shown by the viewer, or the body alone. Credentials found in the
 * text are marked byte by byte so the view draws `••` for them unless
 * revealed; the comparison always runs on the original bytes, and the
 * captured data is never changed. Rows are computed on demand, so a
 * large message costs one pass to find the differing rows and then only
 * the rows in view.
 */

import type { FlowDetail, MessageBody } from '@/api/types'
import { comparerHead, type ComparerTextOptions } from '@/utils/comparer'
import { findSecrets } from '@/utils/secrets'

export const BYTES_PER_ROW = 16

export const BYTE_LIMIT = 1 << 20

export interface MessageBytes {
  bytes:     Uint8Array
  masked:    Uint8Array
  truncated: boolean
}

export interface ByteCell {
  hex:     string
  ascii:   string
  present: boolean
  differs: boolean
  masked:  boolean
}

export interface ByteRow {
  offset:  number
  left:    ByteCell[]
  right:   ByteCell[]
  differs: boolean
}

const encoder = new TextEncoder()

const EMPTY = new Uint8Array(0)

/**
 * Byte ranges of the credentials in a text, as UTF-8 offsets.
 */
export function secretByteRanges(text: string): [number, number][] {
  return findSecrets(text).map(({ start, end }) => [encoder.encode(text.slice(0, start)).length, encoder.encode(text.slice(0, end)).length])
}

/**
 * One flag per byte: 1 where a range covers it.
 */
export function maskFlags(length: number, ranges: [number, number][], shift = 0): Uint8Array {
  const flags = new Uint8Array(length)

  for (const [start, end] of ranges) {
    flags.fill(1, Math.max(0, start + shift), Math.min(length, end + shift))
  }

  return flags
}

/**
 * A body's bytes and the text its credentials are searched in: UTF-8
 * text as is, binary bodies as Latin-1 so offsets are byte offsets.
 */
export function bodyBytes(body: MessageBody | null): { bytes: Uint8Array; ranges: [number, number][] } {
  if (!body?.content) {
    return { bytes: EMPTY, ranges: [] }
  }

  if (body.encoding === 'base64') {
    const binary = atob(body.content)
    const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0))

    return { bytes, ranges: findSecrets(binary).map(({ start, end }): [number, number] => [start, end]) }
  }

  return { bytes: encoder.encode(body.content), ranges: secretByteRanges(body.content) }
}

/**
 * The compared bytes of one side and their credential flags, cut at
 * `BYTE_LIMIT`.
 */
export function messageBytes(flow: FlowDetail | null, options: Pick<ComparerTextOptions, 'part' | 'bodyOnly' | 'ignored'>): MessageBytes {
  if (!flow) {
    return { bytes: EMPTY, masked: EMPTY, truncated: false }
  }

  const body = bodyBytes(options.part === 'request' ? flow.request_body : flow.response_body)
  const headText = options.bodyOnly ? '' : `${comparerHead(flow, options).join('\r\n')}\r\n\r\n`
  const head = encoder.encode(headText)
  const whole = new Uint8Array(head.length + body.bytes.length)

  whole.set(head, 0)
  whole.set(body.bytes, head.length)

  const flags = maskFlags(whole.length, secretByteRanges(headText))

  flags.set(maskFlags(body.bytes.length, body.ranges), head.length)

  const truncated = whole.length > BYTE_LIMIT

  return { bytes: truncated ? whole.slice(0, BYTE_LIMIT) : whole, masked: truncated ? flags.slice(0, BYTE_LIMIT) : flags, truncated }
}

/**
 * Rows needed to show the longer side.
 */
export function byteRowCount(a: MessageBytes, b: MessageBytes): number {
  return Math.ceil(Math.max(a.bytes.length, b.bytes.length) / BYTES_PER_ROW)
}

/**
 * Indexes of the rows where the two sides differ, in one pass.
 */
export function differingRows(a: MessageBytes, b: MessageBytes): number[] {
  const rows: number[] = []
  const length = Math.max(a.bytes.length, b.bytes.length)

  for (let start = 0; start < length; start += BYTES_PER_ROW) {
    for (let index = start; index < Math.min(start + BYTES_PER_ROW, length); index++) {
      if (index >= a.bytes.length || index >= b.bytes.length || a.bytes[index] !== b.bytes[index]) {
        rows.push(start / BYTES_PER_ROW)

        break
      }
    }
  }

  return rows
}

/**
 * The first row of every run of differing rows.
 */
export function byteChangeStarts(rows: number[]): number[] {
  return rows.filter((row, index) => index === 0 || rows[index - 1] !== row - 1)
}

/**
 * An offset as eight hex digits.
 */
export function hexOffset(offset: number): string {
  return offset.toString(16).padStart(8, '0')
}

function cell(side: MessageBytes, other: MessageBytes, index: number, reveal: boolean): ByteCell {
  if (index >= side.bytes.length) {
    return { hex: '', ascii: '', present: false, differs: index < other.bytes.length, masked: false }
  }

  const value = side.bytes[index]!
  const differs = index >= other.bytes.length || other.bytes[index] !== value
  const masked = !reveal && side.masked[index] === 1

  if (masked) {
    return { hex: '••', ascii: '•', present: true, differs, masked }
  }

  const ascii = value >= 0x20 && value <= 0x7e ? String.fromCharCode(value) : '.'

  return { hex: value.toString(16).padStart(2, '0'), ascii, present: true, differs, masked }
}

/**
 * One row of both sides: offset, 16 cells each, and whether it differs.
 */
export function byteRow(a: MessageBytes, b: MessageBytes, row: number, reveal: boolean): ByteRow {
  const offset = row * BYTES_PER_ROW
  const left: ByteCell[] = []
  const right: ByteCell[] = []

  for (let index = offset; index < offset + BYTES_PER_ROW; index++) {
    left.push(cell(a, b, index, reveal))
    right.push(cell(b, a, index, reveal))
  }

  return { offset, left, right, differs: left.some((item) => item.differs) || right.some((item) => item.differs) }
}
