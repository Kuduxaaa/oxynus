/**
 * Byte helpers for the decoder: every step works on bytes so binary data
 * survives a chain; text is UTF-8 on the way in and only when it decodes
 * cleanly on the way out.
 */

const ENCODER = new TextEncoder()
const STRICT = new TextDecoder('utf-8', { fatal: true })
const LOOSE = new TextDecoder('utf-8')

export function utf8(text: string): Uint8Array {
  return ENCODER.encode(text)
}

/**
 * The bytes as UTF-8 text, or null when they are not valid UTF-8.
 */
export function strictText(bytes: Uint8Array): string | null {
  try {
    return STRICT.decode(bytes)
  } catch {
    return null
  }
}

/**
 * The bytes as UTF-8 text; invalid sequences become U+FFFD.
 */
export function looseText(bytes: Uint8Array): string {
  return LOOSE.decode(bytes)
}

/**
 * Text for a step that only makes sense on text; throws when the bytes are
 * not UTF-8, so the step shows a clear error.
 */
export function requireText(bytes: Uint8Array): string {
  const text = strictText(bytes)

  if (text === null) {
    throw new Error('The input is binary, not UTF-8 text')
  }

  return text
}

/**
 * Whether bytes read as text a person can follow: valid UTF-8 with few
 * control characters other than whitespace.
 */
export function isReadable(bytes: Uint8Array): boolean {
  const text = strictText(bytes)

  if (text === null) {
    return false
  }

  if (!text.length) {
    return true
  }

  let control = 0

  for (const char of text) {
    const code = char.codePointAt(0) ?? 0

    if ((code < 32 && code !== 9 && code !== 10 && code !== 13) || code === 127) {
      control += 1
    }
  }

  return control / text.length < 0.05
}

export function toHex(bytes: Uint8Array): string {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
}

/**
 * Bytes from hex, accepting spaces, colons, `0x` and `\x` prefixes.
 */
export function fromHex(input: string): Uint8Array {
  const clean = input.replace(/0x|\\x/gi, '').replace(/[\s:,-]/g, '')

  if (clean.length % 2 !== 0) {
    throw new Error('Hex needs an even number of digits')
  }

  if (!/^[0-9a-f]*$/i.test(clean)) {
    throw new Error('Not hex: only 0-9 and a-f are allowed')
  }

  const bytes = new Uint8Array(clean.length / 2)

  for (let index = 0; index < bytes.length; index += 1) {
    bytes[index] = parseInt(clean.slice(index * 2, index * 2 + 2), 16)
  }

  return bytes
}

/**
 * Offset, hex and ASCII columns, 16 bytes a line, for binary output.
 */
export function hexDump(bytes: Uint8Array, limit = 64 * 1024): string {
  const lines: string[] = []
  const end = Math.min(bytes.length, limit)

  for (let offset = 0; offset < end; offset += 16) {
    const row = bytes.subarray(offset, Math.min(offset + 16, end))
    const hex = Array.from(row, (byte) => byte.toString(16).padStart(2, '0')).join(' ')
    const ascii = Array.from(row, (byte) => (byte >= 32 && byte < 127 ? String.fromCharCode(byte) : '.')).join('')

    lines.push(`${offset.toString(16).padStart(8, '0')}  ${hex.padEnd(47)}  ${ascii}`)
  }

  if (bytes.length > end) {
    lines.push(`… ${(bytes.length - end).toLocaleString()} more bytes`)
  }

  return lines.join('\n')
}

export function concat(parts: Uint8Array[]): Uint8Array {
  const out = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0))

  let offset = 0

  for (const part of parts) {
    out.set(part, offset)
    offset += part.length
  }

  return out
}
