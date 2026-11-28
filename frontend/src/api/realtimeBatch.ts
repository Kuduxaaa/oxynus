/**
 * Batched realtime handlers.
 *
 * A capture burst can deliver hundreds of `proxy.flow` events a second.
 * Handling each one on its own makes every reactive consumer (the
 * history table, its sorting, the host counts) recompute once per event,
 * which keeps the main thread busy for seconds and freezes the tab.
 * `onBatched` collects the messages of one type and hands them over
 * together at most once per `waitMs`, so a burst costs one update per
 * window instead of one per message. Order of arrival is preserved; a
 * handler of another event that must see the queued messages first (a
 * history clear after queued captures) calls `flush()` before acting.
 */

import type { RealtimeMessage } from './types'

export const BATCH_WAIT_MS = 250

interface Subscribable {
  on(type: string, handler: (message: RealtimeMessage<any>) => void): () => void
}

export interface BatchedSubscription {
  /** Hand over the queued messages now. */
  flush: () => void
  /** Unsubscribe and drop anything still queued. */
  stop:  () => void
}

/**
 * Register a handler that receives the messages of `type` in batches.
 *
 * Returns:
 *     The subscription, to flush the queue early or to stop.
 */
export function onBatched<T = unknown>(
  client:  Subscribable,
  type:    string,
  handler: (messages: RealtimeMessage<T>[]) => void,
  waitMs:  number = BATCH_WAIT_MS,
): BatchedSubscription {
  let queue: RealtimeMessage<T>[] = []
  let timer: ReturnType<typeof setTimeout> | null = null

  const flush = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
    }

    timer = null

    const batch = queue
    queue = []

    if (batch.length) {
      handler(batch)
    }
  }

  const off = client.on(type, (message) => {
    queue.push(message as RealtimeMessage<T>)

    timer ??= setTimeout(flush, waitMs)
  })

  const stop = (): void => {
    off()

    if (timer !== null) {
      clearTimeout(timer)
    }

    timer = null
    queue = []
  }

  return { flush, stop }
}
