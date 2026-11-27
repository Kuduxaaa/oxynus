/**
 * Suggest the next step for a value without applying it: compressed
 * magic bytes, JWTs, URL encoding, Base64, hex, entities, escapes and
 * JSON. A suggestion is offered only when that step would succeed.
 */

import { base64Decode } from './base'
import { isReadable, strictText } from './bytes'
import type { OperationId } from './operations'

export interface Suggestion {
  id:     OperationId | 'token'
  reason: string
}

const JWT = /^eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*$/
const JWE = /^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$/

/**
 * Whether a value is a JWS or JWE compact token.
 */
export function looksLikeToken(text: string): boolean {
  const value = text.trim().replace(/^Bearer\s+/i, '')

  return JWT.test(value) || JWE.test(value)
}

function base64Worth(text: string): boolean {
  const value = text.trim()

  if (value.length < 8 || !/^[A-Za-z0-9+/_-]+={0,2}$/.test(value) || /^[0-9a-f]+$/i.test(value) || /^[a-z]+$/i.test(value)) {
    return false
  }

  try {
    const decoded = base64Decode(value)

    return isReadable(decoded) || (decoded[0] === 0x1f && decoded[1] === 0x8b)
  } catch {
    return false
  }
}

function jsonWorth(text: string): boolean {
  const value = text.trim()

  if (!/^[[{]/.test(value)) {
    return false
  }

  try {
    JSON.parse(value)

    return true
  } catch {
    return false
  }
}

/**
 * Suggestions for the next step, most specific first.
 */
export function suggest(bytes: Uint8Array): Suggestion[] {
  const out: Suggestion[] = []

  if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
    out.push({ id: 'gunzip', reason: 'gzip header' })
  }

  if (bytes[0] === 0x78 && [0x01, 0x5e, 0x9c, 0xda].includes(bytes[1] ?? -1)) {
    out.push({ id: 'inflate', reason: 'zlib header' })
  }

  const text = strictText(bytes)

  if (text === null || !text.trim()) {
    return out
  }

  if (looksLikeToken(text)) {
    out.push({ id: 'token', reason: 'JSON Web Token' })
  }

  if (/%[0-9a-f]{2}/i.test(text)) {
    out.push({ id: 'url-decode', reason: 'percent-encoded' })
  }

  if (/&(#x?[0-9a-f]+|[a-z]+);/i.test(text)) {
    out.push({ id: 'html-decode', reason: 'HTML entities' })
  }

  if (/\\u[0-9a-f]{4}|\\x[0-9a-f]{2}/i.test(text)) {
    out.push({ id: 'unicode-decode', reason: 'escape sequences' })
  }

  if (!looksLikeToken(text) && base64Worth(text)) {
    out.push({ id: 'base64-decode', reason: 'Base64' })
  }

  const compact = text.replace(/[\s:]/g, '')

  if (compact.length >= 4 && compact.length % 2 === 0 && /^[0-9a-f]+$/i.test(compact) && /[a-f]/i.test(compact)) {
    out.push({ id: 'hex-decode', reason: 'hex digits' })
  }

  if (jsonWorth(text) && !text.includes('\n')) {
    out.push({ id: 'json-pretty', reason: 'JSON' })
  }

  return out
}
