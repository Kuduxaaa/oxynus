/**
 * Recognise and mask credentials in HTTP headers before they are shown,
 * so a screenshot or a screen share does not leak a live token.
 *
 * Masking is presentation only: the captured message is never changed
 * and the user can reveal the value on purpose.
 */

const SENSITIVE_HEADERS = /^(authorization|proxy-authorization|cookie|set-cookie)$|(token|secret|session|password|passwd|api[-_]?key|auth|credential|signature)/i

const SCHEME = /^(Bearer|Basic|Digest|Token|Negotiate|NTLM|AWS4-HMAC-SHA256)\s+/i

/**
 * Whether a header carries credentials and should be masked.
 */
export function isSensitiveHeader(name: string): boolean {
  return SENSITIVE_HEADERS.test(name.trim())
}

/**
 * Replace a credential with dots, keeping the auth scheme and the length
 * so the user still knows what kind of value it is.
 */
export function maskValue(value: string): string {
  const trimmed = value.trim()
  const scheme = trimmed.match(SCHEME)?.[0] ?? ''
  const secret = trimmed.slice(scheme.length)

  return `${scheme}•••••••• (${secret.length.toLocaleString()} chars hidden)`
}

/**
 * Split a raw header line into name and value; null when the line is not
 * a header.
 */
export function splitHeader(line: string): { name: string; value: string } | null {
  const match = line.match(/^([!#$%&'*+\-.^_`|~0-9A-Za-z]+):\s?(.*)$/)

  return match ? { name: match[1]!, value: match[2]! } : null
}
