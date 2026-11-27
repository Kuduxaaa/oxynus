/**
 * Cookies of one HTTP exchange, read from its headers.
 *
 * Pure functions with no DOM access, so they can be unit tested.
 */

import type { HeaderPair } from '@/api/types'

export interface Cookie {
  name:   string
  value:  string
  domain: string
  flags:  string
}

/**
 * Cookies the client sent, one per `name=value` pair of every `Cookie`
 * header. Their domain is unknown (`—`) and their flag is `sent`.
 */
export function sentCookies(headers: HeaderPair[]): Cookie[] {
  return headers
    .filter(([name]) => name.toLowerCase() === 'cookie')
    .flatMap(([, value]) => value.split(';'))
    .map((pair) => pair.trim())
    .filter(Boolean)
    .map((pair) => {
      const [name = '', ...rest] = pair.split('=')

      return { name, value: rest.join('='), domain: '—', flags: 'sent' }
    })
}

/**
 * Cookies the server set, one per `Set-Cookie` header. The domain comes
 * from the `Domain` attribute (`—` without one); the flags are the
 * attributes without a value (`HttpOnly Secure`), or `set` if none.
 */
export function setCookies(headers: HeaderPair[]): Cookie[] {
  return headers
    .filter(([name]) => name.toLowerCase() === 'set-cookie')
    .map(([, value]) => {
      const [pair = '', ...attributes] = value.split(';').map((part) => part.trim())
      const [name = '', ...rest] = pair.split('=')
      const domain = attributes.find((attribute) => attribute.toLowerCase().startsWith('domain='))
      const flags = attributes.filter((attribute) => !attribute.includes('=')).join(' ')

      return { name, value: rest.join('='), domain: domain ? domain.slice(7) : '—', flags: flags || 'set' }
    })
}

/**
 * Every cookie of an exchange: the ones sent first, then the ones set.
 */
export function exchangeCookies(requestHeaders: HeaderPair[], responseHeaders: HeaderPair[]): Cookie[] {
  return [...sentCookies(requestHeaders), ...setCookies(responseHeaders)]
}
