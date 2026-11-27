/**
 * Offline JSON Web Token inspection: structure, registered claims and
 * expiry. Signatures are shown, never verified, and no secret is ever
 * guessed. Key references (`kid`, `jku`, `x5u`) are data, never fetched.
 */

import { base64Decode } from './base'
import { strictText } from './bytes'

export interface JwsToken {
  kind:      'jws'
  header:    Record<string, unknown>
  payload:   unknown
  signature: string
  parts:     [string, string, string]
}

export interface JweToken {
  kind:   'jwe'
  header: Record<string, unknown>
  parts:  string[]
}

export type Token = JwsToken | JweToken

export type ExpiryState = 'valid' | 'expired' | 'not-yet' | 'no-expiry'

export interface Expiry {
  state:   ExpiryState
  seconds: number | null
}

export const CLAIMS: Record<string, string> = {
  iss: 'Issuer: who created and signed the token',
  sub: 'Subject: who the token is about',
  aud: 'Audience: who the token is meant for',
  exp: 'Expires at',
  nbf: 'Not valid before',
  iat: 'Issued at',
  jti: 'Token id: unique, used against replay',
}

export const TIME_CLAIMS = ['exp', 'nbf', 'iat']

function decodePart(part: string, label: string): unknown {
  let text: string | null

  try {
    text = strictText(base64Decode(part))
  } catch {
    throw new Error(`The ${label} is not Base64url`)
  }

  if (text === null) {
    throw new Error(`The ${label} is not UTF-8`)
  }

  try {
    return JSON.parse(text)
  } catch {
    throw new Error(`The ${label} is not JSON`)
  }
}

/**
 * Parse a compact JWS (3 parts) or JWE (5 parts); a leading "Bearer " is
 * accepted.
 */
export function parseToken(input: string): Token {
  const value = input.trim().replace(/^Bearer\s+/i, '')
  const parts = value.split('.')

  if (parts.length === 5) {
    const header = decodePart(parts[0]!, 'header')

    if (!header || typeof header !== 'object') {
      throw new Error('The header is not a JSON object')
    }

    return { kind: 'jwe', header: header as Record<string, unknown>, parts }
  }

  if (parts.length !== 3) {
    throw new Error('A JWT has three dot-separated parts (five when encrypted)')
  }

  const header = decodePart(parts[0]!, 'header')

  if (!header || typeof header !== 'object' || Array.isArray(header)) {
    throw new Error('The header is not a JSON object')
  }

  return {
    kind:      'jws',
    header:    header as Record<string, unknown>,
    payload:   decodePart(parts[1]!, 'payload'),
    signature: parts[2]!,
    parts:     [parts[0]!, parts[1]!, parts[2]!],
  }
}

/**
 * Validity at `now` (seconds): before `nbf`, after `exp`, or valid; the
 * number of seconds until the next change (or since expiry).
 */
export function expiry(payload: unknown, now: number): Expiry {
  const claims = payload && typeof payload === 'object' ? (payload as Record<string, unknown>) : {}
  const exp = typeof claims.exp === 'number' ? claims.exp : null
  const nbf = typeof claims.nbf === 'number' ? claims.nbf : null

  if (nbf !== null && now < nbf) {
    return { state: 'not-yet', seconds: nbf - now }
  }

  if (exp === null) {
    return { state: 'no-expiry', seconds: null }
  }

  return now >= exp ? { state: 'expired', seconds: now - exp } : { state: 'valid', seconds: exp - now }
}

/**
 * Notes about the algorithm and key references, never judgements about
 * a particular target.
 */
export function headerNotes(header: Record<string, unknown>): { level: 'danger' | 'note'; text: string }[] {
  const notes: { level: 'danger' | 'note'; text: string }[] = []
  const alg = String(header.alg ?? '')

  if (alg.toLowerCase() === 'none') {
    notes.push({ level: 'danger', text: 'alg "none": the token is not signed, so anyone can create one. Check whether the server accepts it.' })
  } else if (/^HS/i.test(alg)) {
    notes.push({ level: 'note', text: `${alg}: a shared-secret signature. Phantom never guesses or tests secrets.` })
  }

  for (const key of ['kid', 'jku', 'x5u']) {
    if (key in header) {
      notes.push({ level: 'note', text: `"${key}" is shown as data; Phantom never fetches it.` })
    }
  }

  return notes
}

/**
 * Compact human duration: "45s", "12m 3s", "5h 20m", "3d 4h".
 */
export function duration(seconds: number): string {
  const value = Math.max(0, Math.round(seconds))

  if (value < 60) {
    return `${value}s`
  }

  if (value < 3600) {
    return `${Math.floor(value / 60)}m ${value % 60}s`
  }

  if (value < 86400) {
    return `${Math.floor(value / 3600)}h ${Math.floor((value % 3600) / 60)}m`
  }

  return `${Math.floor(value / 86400)}d ${Math.floor((value % 86400) / 3600)}h`
}
