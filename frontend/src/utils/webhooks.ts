/**
 * Webhook helpers for the interface: whether a URL points at this
 * machine or a private network (the backend then asks for an explicit
 * confirmation), and the delivery line of the log.
 */

import type { WebhookDelivery } from '@/api/webhookTypes'

const PRIVATE = [/^10\./, /^192\.168\./, /^172\.(1[6-9]|2\d|3[01])\./, /^127\./, /^\[?::1\]?$/, /^\[?f[cd][0-9a-f]{2}:/i]

/**
 * Whether a URL's host is a loopback name or a private address.
 */
export function looksLocal(url: string): boolean {
  let host: string

  try {
    host = new URL(url.trim()).hostname.toLowerCase()
  } catch {
    return false
  }

  return host === 'localhost' || host.endsWith('.localhost') || PRIVATE.some((pattern) => pattern.test(host))
}

/**
 * What answered, in a few characters: the status code, or the error.
 */
export function answerOf(delivery: WebhookDelivery): string {
  if (delivery.response_code !== null) {
    return String(delivery.response_code)
  }

  return delivery.error ?? '—'
}
