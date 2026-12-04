/**
 * Bytes view of a Comparer diff: both messages as hex and ASCII rows of
 * 16 slots, aligned so that an inserted or removed byte leaves a gap on
 * the other side instead of shifting everything after it
 * (`utils/byteAlign`). Each side has its own offsets. Messages too
 * different to align quickly are compared position by position.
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
import { alignBytes, type ByteAlignment } from '@/utils/byteAlign'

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
  offsetB: number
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

const alignments = new WeakMap<MessageBytes, WeakMap<MessageBytes, ByteAlignment>>()

/**
 * The alignment of two sides, computed once per pair.
 */
export function alignment(a: MessageBytes, b: MessageBytes): ByteAlignment {
  let byB = alignments.get(a)

  if (!byB) {
    byB = new WeakMap()
    alignments.set(a, byB)
  }

  let found = byB.get(b)

  if (!found) {
    found = alignBytes(a.bytes, b.bytes)
    byB.set(b, found)
  }

  return found
}

/**
 * Rows needed to show every aligned slot.
 */
export function byteRowCount(a: MessageBytes, b: MessageBytes): number {
  return Math.ceil(alignment(a, b).left.length / BYTES_PER_ROW)
}

function slotDiffers(a: MessageBytes, b: MessageBytes, at: ByteAlignment, slot: number): boolean {
  const left = at.left[slot]!
  const right = at.right[slot]!

  return left < 0 || right < 0 || a.bytes[left] !== b.bytes[right]
}

/**
 * Indexes of the rows where the two sides differ, in one pass.
 */
export function differingRows(a: MessageBytes, b: MessageBytes): number[] {
  const at = alignment(a, b)
  const rows: number[] = []
  const length = at.left.length

  for (let start = 0; start < length; start += BYTES_PER_ROW) {
    for (let slot = start; slot < Math.min(start + BYTES_PER_ROW, length); slot++) {
      if (slotDiffers(a, b, at, slot)) {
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

function cell(side: MessageBytes, index: number, differs: boolean, reveal: boolean): ByteCell {
  if (index < 0) {
    return { hex: '', ascii: '', present: false, differs, masked: false }
  }

  const value = side.bytes[index]!
  const masked = !reveal && side.masked[index] === 1

  if (masked) {
    return { hex: '••', ascii: '•', present: true, differs, masked }
  }

  const ascii = value >= 0x20 && value <= 0x7e ? String.fromCharCode(value) : '.'

  return { hex: value.toString(16).padStart(2, '0'), ascii, present: true, differs, masked }
}

/**
 * The offset a side's row starts at: its first byte in the row, or the
 * next byte it shows after a gap.
 */
function rowOffset(indexes: Int32Array, start: number, length: number): number {
  for (let slot = start; slot < indexes.length; slot++) {
    if (indexes[slot]! >= 0) {
      return indexes[slot]!
    }
  }

  return length
}

/**
 * One row of both sides: each side's offset, 16 cells each, and whether
 * it differs.
 */
export function byteRow(a: MessageBytes, b: MessageBytes, row: number, reveal: boolean): ByteRow {
  const at = alignment(a, b)
  const start = row * BYTES_PER_ROW
  const left: ByteCell[] = []
  const right: ByteCell[] = []

  for (let slot = start; slot < start + BYTES_PER_ROW; slot++) {
    if (slot >= at.left.length) {
      left.push(cell(a, -1, false, reveal))
      right.push(cell(b, -1, false, reveal))

      continue
    }

    const differs = slotDiffers(a, b, at, slot)

    left.push(cell(a, at.left[slot]!, differs, reveal))
    right.push(cell(b, at.right[slot]!, differs, reveal))
  }

  return {
    offset:  rowOffset(at.left, start, a.bytes.length),
    offsetB: rowOffset(at.right, start, b.bytes.length),
    left,
    right,
    differs: left.some((item) => item.differs) || right.some((item) => item.differs),
  }
}
