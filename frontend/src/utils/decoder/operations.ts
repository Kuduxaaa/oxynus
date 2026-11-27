/**
 * Every decoder step: an id, a label, a group for the picker and a
 * transformation from bytes to bytes. All of them run locally in the
 * browser; none sends anything anywhere.
 */

import { base32Decode, base32Encode, base64Decode, base64Encode } from './base'
import { fromHex, requireText, toHex, utf8 } from './bytes'
import { md5 } from './md5'
import { compress, decompress, sha } from './streams'
import { htmlDecode, htmlEncode, qpDecode, qpEncode, unicodeDecode, unicodeEncode, urlDecode, urlEncode } from './text'

export type OperationGroup = 'Decode' | 'Encode' | 'Compression' | 'Format' | 'Text' | 'Hash'

export type OperationId =
  | 'url-decode' | 'url-encode' | 'url-encode-full'
  | 'base64-decode' | 'base64-encode' | 'base64url-encode'
  | 'base32-decode' | 'base32-encode'
  | 'hex-decode' | 'hex-encode'
  | 'html-decode' | 'html-encode'
  | 'unicode-decode' | 'unicode-encode'
  | 'qp-decode' | 'qp-encode'
  | 'gunzip' | 'gzip' | 'inflate' | 'deflate' | 'inflate-raw' | 'deflate-raw'
  | 'json-pretty' | 'json-minify'
  | 'upper' | 'lower' | 'reverse' | 'rot13'
  | 'md5' | 'sha1' | 'sha256' | 'sha384' | 'sha512'

export interface Operation {
  id:    OperationId
  label: string
  group: OperationGroup
  run:   (input: Uint8Array) => Promise<Uint8Array> | Uint8Array
}

function onText(transform: (text: string) => string) {
  return (input: Uint8Array): Uint8Array => utf8(transform(requireText(input)))
}

function rot13(text: string): string {
  return text.replace(/[a-z]/gi, (char) => {
    const base = char <= 'Z' ? 65 : 97

    return String.fromCharCode(((char.charCodeAt(0) - base + 13) % 26) + base)
  })
}

function jsonParse(text: string): unknown {
  try {
    return JSON.parse(text)
  } catch (error) {
    throw new Error(`Not JSON: ${error instanceof Error ? error.message : 'parse error'}`)
  }
}

export const OPERATIONS: Operation[] = [
  { id: 'url-decode',       label: 'URL decode',          group: 'Decode',      run: (input) => urlDecode(input) },
  { id: 'base64-decode',    label: 'Base64 decode',       group: 'Decode',      run: (input) => base64Decode(requireText(input)) },
  { id: 'base32-decode',    label: 'Base32 decode',       group: 'Decode',      run: (input) => base32Decode(requireText(input)) },
  { id: 'hex-decode',       label: 'Hex decode',          group: 'Decode',      run: (input) => fromHex(requireText(input)) },
  { id: 'html-decode',      label: 'HTML entities decode', group: 'Decode',     run: onText(htmlDecode) },
  { id: 'unicode-decode',   label: 'Unicode unescape',    group: 'Decode',      run: onText(unicodeDecode) },
  { id: 'qp-decode',        label: 'Quoted-printable decode', group: 'Decode',  run: (input) => qpDecode(input) },
  { id: 'url-encode',       label: 'URL encode (component)', group: 'Encode',   run: (input) => utf8(urlEncode(input, true)) },
  { id: 'url-encode-full',  label: 'URL encode (full URL)', group: 'Encode',    run: (input) => utf8(urlEncode(input, false)) },
  { id: 'base64-encode',    label: 'Base64 encode',       group: 'Encode',      run: (input) => utf8(base64Encode(input)) },
  { id: 'base64url-encode', label: 'Base64url encode',    group: 'Encode',      run: (input) => utf8(base64Encode(input, true)) },
  { id: 'base32-encode',    label: 'Base32 encode',       group: 'Encode',      run: (input) => utf8(base32Encode(input)) },
  { id: 'hex-encode',       label: 'Hex encode',          group: 'Encode',      run: (input) => utf8(toHex(input)) },
  { id: 'html-encode',      label: 'HTML entities encode', group: 'Encode',     run: onText(htmlEncode) },
  { id: 'unicode-encode',   label: 'Unicode escape',      group: 'Encode',      run: onText(unicodeEncode) },
  { id: 'qp-encode',        label: 'Quoted-printable encode', group: 'Encode',  run: (input) => utf8(qpEncode(input)) },
  { id: 'gunzip',           label: 'Gunzip',              group: 'Compression', run: (input) => decompress(input, 'gzip') },
  { id: 'inflate',          label: 'Inflate (zlib)',      group: 'Compression', run: (input) => decompress(input, 'deflate') },
  { id: 'inflate-raw',      label: 'Inflate (raw)',       group: 'Compression', run: (input) => decompress(input, 'deflate-raw') },
  { id: 'gzip',             label: 'Gzip',                group: 'Compression', run: (input) => compress(input, 'gzip') },
  { id: 'deflate',          label: 'Deflate (zlib)',      group: 'Compression', run: (input) => compress(input, 'deflate') },
  { id: 'deflate-raw',      label: 'Deflate (raw)',       group: 'Compression', run: (input) => compress(input, 'deflate-raw') },
  { id: 'json-pretty',      label: 'JSON pretty',         group: 'Format',      run: onText((text) => JSON.stringify(jsonParse(text), null, 2)) },
  { id: 'json-minify',      label: 'JSON minify',         group: 'Format',      run: onText((text) => JSON.stringify(jsonParse(text))) },
  { id: 'upper',            label: 'Upper case',          group: 'Text',        run: onText((text) => text.toUpperCase()) },
  { id: 'lower',            label: 'Lower case',          group: 'Text',        run: onText((text) => text.toLowerCase()) },
  { id: 'reverse',          label: 'Reverse',             group: 'Text',        run: onText((text) => Array.from(text).reverse().join('')) },
  { id: 'rot13',            label: 'ROT13',               group: 'Text',        run: onText(rot13) },
  { id: 'md5',              label: 'MD5',                 group: 'Hash',        run: (input) => utf8(md5(input)) },
  { id: 'sha1',             label: 'SHA-1',               group: 'Hash',        run: async (input) => utf8(await sha(input, 'SHA-1')) },
  { id: 'sha256',           label: 'SHA-256',             group: 'Hash',        run: async (input) => utf8(await sha(input, 'SHA-256')) },
  { id: 'sha384',           label: 'SHA-384',             group: 'Hash',        run: async (input) => utf8(await sha(input, 'SHA-384')) },
  { id: 'sha512',           label: 'SHA-512',             group: 'Hash',        run: async (input) => utf8(await sha(input, 'SHA-512')) },
]

export const OPERATION_GROUPS: OperationGroup[] = ['Decode', 'Encode', 'Compression', 'Format', 'Text', 'Hash']

export function operation(id: OperationId): Operation {
  const found = OPERATIONS.find((item) => item.id === id)

  if (!found) {
    throw new Error(`Unknown step ${id}`)
  }

  return found
}
