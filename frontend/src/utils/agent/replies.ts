/**
 * Agent replies as the reader handles them: the Markdown of one agent
 * turn (its written text, without tool activity, reasoning or
 * approvals) for Copy and Quote, whether that reply is complete, which
 * agent turn is the latest (its actions stay visible), and the short
 * trailing time of a conversation row ("2m", "4h", "3d").
 */

import type { Message } from '@/api/bridgeTypes'
import { shortNow, shortUnit } from '@/i18n/format'
import { messageShape } from './activity'
import type { ThreadItem, ThreadTurn } from './turns'

export interface Reply {
  markdown: string
  done:     boolean
}

function written(items: ThreadItem[]): Message[] {
  return items.flatMap((item) => (item.kind === 'message' && messageShape(item.message) === 'text' ? [item.message] : []))
}

/**
 * The reply an agent turn wrote, or null when it wrote nothing yet.
 *
 * Args:
 *   items: The turn's items.
 *   textOf: The shown text of a message (streams assembled, secrets masked by the caller when needed).
 */
export function turnReply(items: ThreadItem[], textOf: (message: Message) => string): Reply | null {
  const messages = written(items)
  const markdown = messages.map((message) => textOf(message).trim()).filter(Boolean).join('\n\n')

  if (!markdown) {
    return null
  }

  return { markdown, done: messages.every((message) => !message.streaming) }
}

/**
 * The key of the last agent turn, whose actions stay visible.
 */
export function latestAgentTurn(turns: ThreadTurn[]): string | null {
  for (let index = turns.length - 1; index >= 0; index -= 1) {
    if (turns[index]!.speaker === 'agent') {
      return turns[index]!.key
    }
  }

  return null
}

/**
 * How long ago, in the fewest characters a list row can hold.
 */
export function shortAgo(value: string | null, now: Date = new Date()): string {
  const at = value ? new Date(value).getTime() : Number.NaN

  if (Number.isNaN(at)) {
    return ''
  }

  const minutes = Math.max(0, Math.round((now.getTime() - at) / 60_000))

  if (minutes < 1) {
    return shortNow()
  }

  if (minutes < 60) {
    return shortUnit(minutes, 'minutes')
  }

  if (minutes < 1440) {
    return shortUnit(Math.round(minutes / 60), 'hours')
  }

  return minutes < 1440 * 30 ? shortUnit(Math.round(minutes / 1440), 'days') : shortUnit(Math.round(minutes / (1440 * 30)), 'months')
}
