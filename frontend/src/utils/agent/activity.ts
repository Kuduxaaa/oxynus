/**
 * How each message of a conversation is shown: the user's words as a
 * quiet surface, an agent's text as Markdown, a model's reasoning as a
 * collapsible thinking block, tool calls, results and progress grouped
 * into collapsed steps (`tools.ts`), errors with what went wrong, and
 * approval requests as cards.
 */

import type { Delivery, Message, Task, TaskState } from '@/api/bridgeTypes'

export type MessageShape = 'user' | 'text' | 'reasoning' | 'activity' | 'error' | 'approval' | 'system'

const ACTIVITY_LABELS: Record<string, string> = {
  tool_call:         'Tool',
  tool_result:       'Result',
  progress:          'Progress',
  attachment:        'Attached',
  approval_response: 'Decision',
}

/**
 * The shape a message is drawn with.
 */
export function messageShape(message: Message): MessageShape {
  if (message.type === 'approval_response') {
    return 'activity'
  }

  if (message.sender.kind === 'user') {
    return 'user'
  }

  if (message.type === 'approval_request') {
    return 'approval'
  }

  if (message.type === 'error') {
    return 'error'
  }

  if (message.type === 'reasoning') {
    return 'reasoning'
  }

  if (message.type in ACTIVITY_LABELS) {
    return 'activity'
  }

  return message.sender.kind === 'system' ? 'system' : 'text'
}

/**
 * The collapsed line of an activity message: its label and the first
 * line of its content, shortened.
 */
export function activityLine(message: Message, limit = 140): { label: string; text: string; more: boolean } {
  const content = message.content.trim()
  const first = content.split('\n')[0] ?? ''
  const text = first.length > limit ? `${first.slice(0, limit - 1)}…` : first

  return { label: ACTIVITY_LABELS[message.type] ?? message.type, text, more: content.length > text.length || content.includes('\n') }
}

/**
 * The quiet delivery note under a user message; nothing once delivered.
 */
export function deliveryLabel(delivery: Delivery, online: boolean, reason: string | null): string | null {
  if (delivery === 'queued') {
    return online ? 'Sent · waiting for the agent to pick it up' : 'Queued · sends when the agent connects'
  }

  if (delivery === 'failed') {
    return reason ? `Not delivered · ${reason.replace(/_/g, ' ')}` : 'Not delivered'
  }

  return null
}

const OPEN: TaskState[] = ['queued', 'delivered', 'running', 'awaiting_approval', 'paused']

/**
 * Whether a task can still change.
 */
export function isOpenTask(task: Task): boolean {
  return OPEN.includes(task.state)
}

const TASK_LABELS: Record<TaskState, string> = {
  queued:            'Queued',
  delivered:         'Picked up',
  running:           'Running',
  awaiting_approval: 'Waiting for approval',
  paused:            'Paused',
  completed:         'Done',
  failed:            'Failed',
  cancelled:         'Cancelled',
  expired:           'Expired',
}

/**
 * A task's state and progress in one line ("Running · 40% · reading");
 * a finished task shows only its state (its last progress is stale).
 */
export function taskLine(task: Task): string {
  const parts = [TASK_LABELS[task.state]]
  const percent = task.progress?.percent

  if (typeof percent === 'number' && task.state === 'running') {
    parts.push(`${Math.round(percent)}%`)
  }

  const text = task.state === 'failed' ? task.error?.message ?? task.error?.code : isOpenTask(task) ? task.progress?.text : null

  if (text) {
    parts.push(text)
  }

  return parts.join(' · ')
}
