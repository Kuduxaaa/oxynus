/**
 * Scope pattern rules, mirroring `backend/app/core/scope_patterns.py` so
 * the scope editor can explain a mistake before saving. The backend stays
 * the authority and validates again.
 *
 * Accepted: an exact host, a `*.` suffix (subdomains only, not the apex),
 * an IP literal, or a CIDR range. A pasted URL is reduced to its host.
 */

const LABEL = /^(?!-)[a-z0-9_-]{1,63}(?<!-)$/
const IPV4 = /^(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}$/
const IPV6 = /^[0-9a-f:.]+$/

export type ScopeCheck = { pattern: string } | { error: string }

function isIp(value: string): boolean {
  return IPV4.test(value) || (value.includes(':') && IPV6.test(value) && value.split('::').length <= 2)
}

function validName(name: string): boolean {
  return name.length > 0 && name.length <= 253 && name.split('.').every((label) => LABEL.test(label))
}

function cidr(value: string): string | null {
  const [address = '', bits = '', extra] = value.split('/')

  if (extra !== undefined || !/^\d{1,3}$/.test(bits) || !isIp(address)) {
    return null
  }

  const max = address.includes(':') ? 128 : 32

  return Number(bits) <= max ? `${address}/${Number(bits)}` : null
}

/**
 * Canonical form of a scope pattern, or the reason it is refused.
 */
export function checkScopePattern(input: string): ScopeCheck {
  let raw = input.trim().toLowerCase()

  if (!raw) {
    return { error: 'Enter a host, *.domain, IP or CIDR range' }
  }

  if (/^[a-z][a-z0-9+.-]*:\/\//.test(raw)) {
    try {
      raw = new URL(raw).hostname
    } catch {
      return { error: 'Not a valid URL' }
    }
  }

  if (raw.includes('/')) {
    const range = cidr(raw)

    return range ? { pattern: range } : { error: 'Not a valid CIDR range, e.g. 10.0.0.0/24' }
  }

  const wildcard = raw.startsWith('*.')
  const host = (wildcard ? raw.slice(2) : raw).replace(/^\[|\]$/g, '').replace(/\.$/, '')

  if (isIp(host)) {
    return wildcard ? { error: 'A wildcard needs a domain, like *.example.com' } : { pattern: host }
  }

  if (host.includes('*')) {
    return { error: 'Only a leading *. is allowed, e.g. *.example.com' }
  }

  if (/:\d+$/.test(host)) {
    return { error: 'Leave out the port: scope applies to every port' }
  }

  if (!validName(host)) {
    return { error: 'Give a host name, *.domain, IP or CIDR range' }
  }

  return { pattern: wildcard ? `*.${host}` : host }
}

/**
 * Short description of what a canonical pattern covers.
 */
export function describePattern(pattern: string): string {
  if (pattern.includes('/')) {
    return 'Every address in this range'
  }

  if (pattern.startsWith('*.')) {
    return `Every subdomain of ${pattern.slice(2)}, not ${pattern.slice(2)} itself`
  }

  return isIp(pattern) ? 'This address only' : 'This host only'
}
