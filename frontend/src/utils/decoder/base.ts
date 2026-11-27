/**
 * Base64 (standard and URL-safe) and Base32 (RFC 4648) on bytes.
 * Decoding is forgiving about whitespace, the alphabet variant and
 * missing padding, and strict about anything else.
 */

const BASE32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'

export function base64Encode(bytes: Uint8Array, urlSafe = false): string {
  let binary = ''

  for (let index = 0; index < bytes.length; index += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(index, index + 0x8000))
  }

  const encoded = btoa(binary)

  return urlSafe ? encoded.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') : encoded
}

/**
 * Bytes from Base64 in either alphabet, repairing missing padding.
 */
export function base64Decode(input: string): Uint8Array {
  const clean = input.replace(/\s+/g, '').replace(/-/g, '+').replace(/_/g, '/').replace(/=+$/, '')

  if (!/^[A-Za-z0-9+/]*$/.test(clean)) {
    throw new Error('Not Base64: unexpected characters')
  }

  if (clean.length % 4 === 1) {
    throw new Error('Not Base64: the length cannot be valid')
  }

  const binary = atob(clean + '='.repeat((4 - (clean.length % 4)) % 4))
  const bytes = new Uint8Array(binary.length)

  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index)
  }

  return bytes
}

export function base32Encode(bytes: Uint8Array): string {
  let bits = 0
  let value = 0
  let out = ''

  for (const byte of bytes) {
    value = (value << 8) | byte
    bits += 8

    while (bits >= 5) {
      out += BASE32[(value >>> (bits - 5)) & 31]
      bits -= 5
    }
  }

  if (bits > 0) {
    out += BASE32[(value << (5 - bits)) & 31]
  }

  return out + '='.repeat((8 - (out.length % 8)) % 8)
}

/**
 * Bytes from Base32, ignoring case, whitespace and padding.
 */
export function base32Decode(input: string): Uint8Array {
  const clean = input.replace(/\s+/g, '').replace(/=+$/, '').toUpperCase()
  const out: number[] = []

  let bits = 0
  let value = 0

  for (const char of clean) {
    const index = BASE32.indexOf(char)

    if (index < 0) {
      throw new Error(`Not Base32: unexpected character "${char}"`)
    }

    value = (value << 5) | index
    bits += 5

    if (bits >= 8) {
      out.push((value >>> (bits - 8)) & 255)
      bits -= 8
    }
  }

  return new Uint8Array(out)
}
