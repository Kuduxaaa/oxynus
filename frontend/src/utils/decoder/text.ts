/**
 * Text encodings: URL, HTML entities, Unicode escapes and
 * quoted-printable. URL and quoted-printable decoding work on bytes, so
 * percent-encoded binary survives the step.
 */

import { concat } from './bytes'

const NAMED: Record<string, string> = {
  amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', copy: '©', reg: '®', trade: '™',
  hellip: '…', ndash: '–', mdash: '—', lsquo: '‘', rsquo: '’', ldquo: '“', rdquo: '”', laquo: '«',
  raquo: '»', bull: '•', middot: '·', euro: '€', pound: '£', yen: '¥', cent: '¢', sect: '§', deg: '°',
  times: '×', divide: '÷', plusmn: '±', para: '¶', iexcl: '¡', iquest: '¿', shy: '­',
}

function isHex(byte: number): boolean {
  return (byte >= 48 && byte <= 57) || (byte >= 65 && byte <= 70) || (byte >= 97 && byte <= 102)
}

/**
 * Percent-decode to bytes. With `plus`, `+` means a space (form
 * encoding). A `%` not followed by two hex digits is kept as is.
 */
export function urlDecode(input: Uint8Array, plus = true): Uint8Array {
  const out: number[] = []

  for (let index = 0; index < input.length; index += 1) {
    const byte = input[index]!

    if (byte === 0x25 && index + 2 < input.length && isHex(input[index + 1]!) && isHex(input[index + 2]!)) {
      out.push(parseInt(String.fromCharCode(input[index + 1]!, input[index + 2]!), 16))
      index += 2
    } else if (plus && byte === 0x2b) {
      out.push(0x20)
    } else {
      out.push(byte)
    }
  }

  return new Uint8Array(out)
}

/**
 * Percent-encode. `component` escapes everything but unreserved
 * characters; otherwise characters with a meaning in a URL are kept.
 */
export function urlEncode(input: Uint8Array, component = true): string {
  const keep = component ? /[A-Za-z0-9\-_.~]/ : /[A-Za-z0-9\-_.~!*'();:@&=+$,/?#[\]]/

  return Array.from(input, (byte) => {
    const char = String.fromCharCode(byte)

    return byte < 128 && keep.test(char) ? char : `%${byte.toString(16).toUpperCase().padStart(2, '0')}`
  }).join('')
}

export function htmlDecode(input: string): string {
  return input.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]*);/gi, (match, body: string) => {
    if (body[0] === '#') {
      const code = body[1] === 'x' || body[1] === 'X' ? parseInt(body.slice(2), 16) : parseInt(body.slice(1), 10)

      return code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : match
    }

    return NAMED[body.toLowerCase()] ?? match
  })
}

export function htmlEncode(input: string): string {
  return input.replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char] ?? char)
}

/**
 * Decode `\uXXXX` (with surrogate pairs), `\u{X…}` and `\xXX` escapes.
 */
export function unicodeDecode(input: string): string {
  return input
    .replace(/\\u\{([0-9a-f]{1,6})\}/gi, (match, hex: string) => {
      const code = parseInt(hex, 16)

      return code <= 0x10ffff ? String.fromCodePoint(code) : match
    })
    .replace(/\\u([0-9a-f]{4})/gi, (_match, hex: string) => String.fromCharCode(parseInt(hex, 16)))
    .replace(/\\x([0-9a-f]{2})/gi, (_match, hex: string) => String.fromCharCode(parseInt(hex, 16)))
}

/**
 * Escape every character outside printable ASCII as `\uXXXX`.
 */
export function unicodeEncode(input: string): string {
  let out = ''

  for (let index = 0; index < input.length; index += 1) {
    const code = input.charCodeAt(index)

    out += code >= 32 && code < 127 ? input[index] : `\\u${code.toString(16).padStart(4, '0')}`
  }

  return out
}

/**
 * Quoted-printable decoding: `=XX` bytes and `=` soft line breaks.
 */
export function qpDecode(input: Uint8Array): Uint8Array {
  const text = Array.from(input, (byte) => String.fromCharCode(byte)).join('')
  const parts: Uint8Array[] = []
  const pattern = /=(\r?\n|[0-9A-F]{2})/gi

  let last = 0

  for (const match of text.matchAll(pattern)) {
    parts.push(input.subarray(last, match.index))

    if (!/^\r?\n$/.test(match[1]!)) {
      parts.push(new Uint8Array([parseInt(match[1]!, 16)]))
    }

    last = (match.index ?? 0) + match[0].length
  }

  parts.push(input.subarray(last))

  return concat(parts)
}

/**
 * Quoted-printable encoding with soft line breaks at 76 characters.
 */
export function qpEncode(input: Uint8Array): string {
  let out = ''
  let line = 0

  for (const byte of input) {
    if (byte === 10) {
      out += '\n'
      line = 0

      continue
    }

    const piece = (byte >= 33 && byte <= 126 && byte !== 61) || byte === 32 || byte === 9 || byte === 13
      ? String.fromCharCode(byte)
      : `=${byte.toString(16).toUpperCase().padStart(2, '0')}`

    if (line + piece.length > 75) {
      out += '=\n'
      line = 0
    }

    out += piece
    line += piece.length
  }

  return out
}
