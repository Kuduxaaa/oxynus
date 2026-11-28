/**
 * The rows of a conversation in reading order: its messages by `seq`,
 * each task placed after the last message written before it, then the
 * sends still on their way to Phantom.
 */

import type { Message, Task } from '@/api/bridgeTypes'
import { t } from '@/i18n'
import type { PendingSend } from './outbox'

export type TimelineRow =
  | { kind: 'message'; key: string; message: Message }
  | { kind: 'task'; key: string; task: Task }
  | { kind: 'pending'; key: string; pending: PendingSend }

function time(value: string | null): number {
  return Date.parse(value ?? '') || 0
}

/**
 * Interleave messages, tasks and pending sends.
 */
export function timeline(messages: Message[], tasks: Task[], pending: PendingSend[]): TimelineRow[] {
  const rows: TimelineRow[] = []
  const queue = [...tasks].sort((left, right) => time(left.created_at) - time(right.created_at) || left.id - right.id)

  for (const message of messages) {
    while (queue.length && time(queue[0]!.created_at) < time(message.created_at)) {
      const task = queue.shift()!

      rows.push({ kind: 'task', key: `task-${task.id}`, task })
    }

    rows.push({ kind: 'message', key: `message-${message.id}`, message })
  }

  for (const task of queue) {
    rows.push({ kind: 'task', key: `task-${task.id}`, task })
  }

  for (const item of pending) {
    rows.push({ kind: 'pending', key: item.localId, pending: item })
  }

  return rows
}

/**
 * A conversation title from its first message: the first line, without
 * Markdown marks or mention syntax, shortened.
 */
export function titleFrom(text: string, limit = 60): string {
  const line = text
    .replace(/\[\[[a-z_]+:[^\]|]+\|([^\]]+)\]\]/g, '$1')
    .replace(/\[\[([a-z_]+):([^\]]+)\]\]/g, '$1 $2')
    .split('\n')
    .map((item) => item.replace(/^[>#*\-\s]+/, '').replace(/[*_`]/g, '').trim())
    .find(Boolean) ?? ''

  return line.length > limit ? `${line.slice(0, limit - 1)}…` : line || t('agent.conversation.untitled')
}
