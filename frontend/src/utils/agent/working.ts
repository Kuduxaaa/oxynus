/**
 * Whether the agent of a conversation is busy with it right now, read
 * from the conversation itself: the newest message is the user's and the
 * agent has taken it (delivered), or the newest agent message is a step
 * on the way to an answer (a tool call or result, progress, finished
 * reasoning) rather than the answer. A reply that is streaming shows
 * itself, an approval waits on the user and a queued message has its own
 * note, so none of those counts as working. Neither does a turn whose
 * task already ended after the newest message (cancelled, failed or
 * done without a reply): nothing is coming.
 */

import type { Message } from '@/api/bridgeTypes'
import { shortDuration } from '@/i18n/format'
import { isOpenTask } from './activity'
import type { TimelineRow } from './timeline'

export interface Working {
  since: string | null
}

const STEPS = new Set<Message['type']>(['tool_call', 'tool_result', 'progress', 'reasoning'])

/**
 * The busy state for the rows of one conversation, or null when idle.
 */
export function workingState(rows: TimelineRow[], online: boolean): Working | null {
  if (!online) {
    return null
  }

  let index = rows.length - 1

  while (index >= 0 && rows[index]!.kind === 'task') {
    index -= 1
  }

  const last = rows[index]

  if (!last || last.kind !== 'message') {
    return null
  }

  const after = rows.slice(index + 1).flatMap((row) => (row.kind === 'task' ? [row.task] : []))

  if (after.length && !after.some(isOpenTask)) {
    return null
  }

  const message = last.message

  if (message.sender.kind === 'user') {
    return message.delivery === 'delivered' ? { since: message.delivered_at ?? message.created_at } : null
  }

  if (message.streaming) {
    return message.content ? null : { since: message.created_at }
  }

  return STEPS.has(message.type) ? { since: message.created_at } : null
}

/**
 * How long the agent has been at it, as a short label (`12s`, `3m 05s`).
 */
export function elapsedLabel(since: string | null, now: number): string {
  const start = Date.parse(since ?? '')

  if (!start) {
    return ''
  }

  const seconds = Math.max(0, Math.floor((now - start) / 1000))

  return shortDuration(seconds)
}
