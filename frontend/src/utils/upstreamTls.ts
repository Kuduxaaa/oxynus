/**
 * Helpers for upstream TLS verification exceptions.
 *
 * The backend is the authority on patterns (`app/core/tls/patterns.py`);
 * these checks mirror it so the settings card can explain a mistake
 * before saving. A pattern is an exact host, an IP literal or a leading
 * `*.` suffix; a pasted URL is reduced to its host, never widened.
 */

import type { UpstreamTls, UpstreamTlsInput } from '@/api/types'

export const TLS_FAILURE_PREFIX = 'Upstream TLS verification failed'

const LABEL = /^(?!-)[a-z0-9_-]{1,63}(?<!-)$/
const IPV4 = /^(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}$/
const IPV6 = /^[0-9a-f:.]+$/

/**
 * Whether a flow or replay error is an upstream certificate failure.
 */
export function isTlsFailure(error: string | null | undefined): boolean {
  return Boolean(error?.startsWith(TLS_FAILURE_PREFIX))
}

function validName(name: string): boolean {
  return Boolean(name) && name.length <= 253 && name.split('.').every((label) => LABEL.test(label))
}

function isIp(value: string): boolean {
  return IPV4.test(value) || (value.includes(':') && IPV6.test(value))
}

/**
 * Canonical form of an exception pattern, or the reason it is invalid.
 */
export function normalizeHostPattern(input: string): { pattern: string } | { error: string } {
  let raw = input.trim()

  if (!raw) {
    return { error: 'Enter a host' }
  }

  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(raw)) {
    try {
      raw = new URL(raw).hostname
    } catch {
      return { error: 'Not a valid URL' }
    }
  }

  const wildcard = raw.startsWith('*.')
  const host = (wildcard ? raw.slice(2) : raw).toLowerCase().replace(/^\[|\]$/g, '').replace(/\.$/, '')

  if (isIp(host)) {
    return wildcard ? { error: 'A wildcard needs a domain, like *.example.com' } : { pattern: host }
  }

  if (host.includes('*')) {
    return { error: 'A wildcard is only allowed as a leading *.' }
  }

  if (!validName(host)) {
    return { error: 'Give a host name or IP address, without port or path' }
  }

  return { pattern: wildcard ? `*.${host}` : host }
}

/**
 * The PUT body that keeps the current settings, with changes applied.
 */
export function tlsInput(settings: UpstreamTls, change: Partial<UpstreamTlsInput> = {}): UpstreamTlsInput {
  return {
    allow_insecure: settings.allow_insecure,
    insecure_hosts: [...settings.insecure_hosts],
    ca_bundle:      settings.ca_bundle,
    ...change,
  }
}

/**
 * Whether an exception pattern already covers a host.
 */
export function coveredBy(patterns: string[], host: string): string | null {
  const value = host.toLowerCase().replace(/^\[|\]$/g, '').replace(/\.$/, '')

  return patterns.find((pattern) => (pattern.startsWith('*.') ? value.endsWith(pattern.slice(1)) : pattern === value)) ?? null
}
