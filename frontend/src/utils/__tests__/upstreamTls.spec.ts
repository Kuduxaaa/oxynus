import { describe, expect, it } from 'vitest'
import { coveredBy, isTlsFailure, normalizeHostPattern, tlsInput } from '../upstreamTls'

describe('normalizeHostPattern', () => {
  it.each([
    ['staging.example.com', 'staging.example.com'],
    ['  API.Example.COM. ', 'api.example.com'],
    ['*.internal.test', '*.internal.test'],
    ['https://staging.example.com:8443/login?x=1', 'staging.example.com'],
    ['10.0.0.12', '10.0.0.12'],
    ['[::1]', '::1'],
    ['under_score.example.com', 'under_score.example.com'],
  ])('accepts %s as %s', (input, pattern) => {
    expect(normalizeHostPattern(input)).toEqual({ pattern })
  })

  it.each([
    [''],
    ['example.com:8443'],
    ['example.com/path'],
    ['a.*.example.com'],
    ['*'],
    ['*.10.0.0.1'],
    ['-bad.example.com'],
    ['two words.com'],
  ])('rejects %j', (input) => {
    expect(normalizeHostPattern(input)).toHaveProperty('error')
  })
})

describe('isTlsFailure', () => {
  it('recognises the backend message', () => {
    expect(isTlsFailure('Upstream TLS verification failed: self-signed certificate. The request was not sent to a.test.')).toBe(true)
    expect(isTlsFailure('Connection refused')).toBe(false)
    expect(isTlsFailure(null)).toBe(false)
  })
})

describe('coveredBy', () => {
  const patterns = ['staging.example.com', '*.internal.test']

  it('matches exact hosts and names below a wildcard, not the apex', () => {
    expect(coveredBy(patterns, 'STAGING.example.com')).toBe('staging.example.com')
    expect(coveredBy(patterns, 'a.b.internal.test')).toBe('*.internal.test')
    expect(coveredBy(patterns, 'internal.test')).toBeNull()
    expect(coveredBy(patterns, 'evilinternal.test')).toBeNull()
    expect(coveredBy(patterns, 'example.com')).toBeNull()
  })
})

describe('tlsInput', () => {
  it('keeps saved values and never sends verify_default', () => {
    const input = tlsInput(
      { allow_insecure: false, insecure_hosts: ['a.test'], ca_bundle: '/ca.pem', verify_default: true },
      { insecure_hosts: ['a.test', 'b.test'] },
    )

    expect(input).toEqual({ allow_insecure: false, insecure_hosts: ['a.test', 'b.test'], ca_bundle: '/ca.pem' })
  })
})
