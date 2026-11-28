/**
 * The timeline as turns: consecutive rows of one speaker (the user, the
 * agent, the system) form a turn, drawn with one header and a tight
 * rhythm inside, a wider gap between turns. Consecutive tool activity
 * inside an agent turn collapses into one `tools` item (an approval card
 * or a task line between a call and its result does not split it), so
 * the agent's text stays the visual focus.
 */

import type { Message } from '@/api/bridgeTypes'
import { isOpenTask, messageShape } from './activity'
import type { TimelineRow } from './timeline'

export type Speaker = 'user' | 'agent' | 'system'

export type ThreadItem =
  | TimelineRow
  | { kind: 'tools'; key: string; messages: Message[]; live: boolean }

export interface ThreadTurn {
  key:     string
  speaker: Speaker
  at:      string | null
  items:   ThreadItem[]
}

function speakerOf(row: TimelineRow): Speaker {
  if (row.kind === 'pending') {
    return 'user'
  }

  if (row.kind === 'task') {
    return 'agent'
  }

  const shape = messageShape(row.message)

  return shape === 'user' ? 'user' : shape === 'system' ? 'system' : 'agent'
}

function startOf(row: TimelineRow): string | null {
  if (row.kind === 'message') {
    return row.message.created_at
  }

  return row.kind === 'task' ? row.task.created_at : null
}

function isActivity(row: TimelineRow): row is Extract<TimelineRow, { kind: 'message' }> {
  return row.kind === 'message' && messageShape(row.message) === 'activity'
}

/**
 * Group timeline rows into turns.
 *
 * A tool group is `live` while nothing but approvals and open tasks follow it
 * (its calls without a result are still running or waiting).
 */
export function threadTurns(rows: TimelineRow[]): ThreadTurn[] {
  const turns: ThreadTurn[] = []

  for (const row of rows) {
    const speaker = speakerOf(row)
    let turn = turns[turns.length - 1]

    if (!turn || turn.speaker !== speaker) {
      turn = { key: `turn-${row.key}`, speaker, at: startOf(row), items: [] }
      turns.push(turn)
    }

    if (isActivity(row)) {
      const group = openGroup(turn.items)

      if (group) {
        group.messages.push(row.message)
      } else {
        turn.items.push({ kind: 'tools', key: `tools-${row.message.id}`, messages: [row.message], live: false })
      }

      continue
    }

    turn.items.push(row)
  }

  markLive(turns)

  return turns
}

/**
 * The tool group new activity joins: the last item, or the group just
 * before the approvals and tasks that interrupted it (a call, its
 * approval card, then its result stay one step).
 */
function openGroup(items: ThreadItem[]): Extract<ThreadItem, { kind: 'tools' }> | null {
  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index]!

    if (item.kind === 'tools') {
      return item
    }

    if (!isInterruption(item)) {
      return null
    }
  }

  return null
}

function isInterruption(item: ThreadItem): boolean {
  return item.kind === 'task' || (item.kind === 'message' && messageShape(item.message) === 'approval')
}

function markLive(turns: ThreadTurn[]): void {
  const items = turns.flatMap((turn) => turn.items)

  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index]!

    if (item.kind === 'tools') {
      item.live = true

      return
    }

    const quiet = (item.kind === 'task' && isOpenTask(item.task)) || (item.kind === 'message' && messageShape(item.message) === 'approval')

    if (!quiet) {
      return
    }
  }
}
