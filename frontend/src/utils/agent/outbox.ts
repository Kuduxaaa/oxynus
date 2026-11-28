/**
 * Sends in flight. Each composer send gets one `Idempotency-Key`; when
 * the request fails before Phantom answered (the network, a restart),
 * Retry sends it again with the same key, so the message is stored once
 * however many times it is retried. A message Phantom stored and later
 * marked failed is retried through the Bridge's retry route instead.
 */

import type { BridgeRef, MessageCreate } from '@/api/bridgeTypes'

export interface PendingSend {
  localId:        string
  conversationId: number
  key:            string
  input:          MessageCreate
  state:          'sending' | 'error'
  error:          string | null
  createdAt:      number
}

let counter = 0

/**
 * A new idempotency key: random where the browser offers it, unique per
 * page otherwise.
 */
export function newKey(): string {
  const random = globalThis.crypto?.randomUUID?.()

  counter += 1

  return random ?? `send-${Date.now().toString(36)}-${counter}`
}

/**
 * A send about to start.
 */
export function createPending(conversationId: number, content: string, refs: BridgeRef[], makeKey: () => string = newKey): PendingSend {
  const key = makeKey()

  return {
    localId:   `local-${key}`,
    conversationId,
    key,
    input:     { type: 'text', content, refs },
    state:     'sending',
    error:     null,
    createdAt: Date.now(),
  }
}

/**
 * The same send, tried again with its original key.
 */
export function retryPending(pending: PendingSend): PendingSend {
  return { ...pending, state: 'sending', error: null }
}

/**
 * The same send, marked as not stored.
 */
export function failPending(pending: PendingSend, error: string): PendingSend {
  return { ...pending, state: 'error', error }
}
