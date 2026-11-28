/**
 * Carry out one agent interface action in this window
 * (`docs/agents/ui-control.md`) and build the answer the agent gets.
 *
 * In order: refuse an action for another window; decline it when the
 * user switched "Let agents navigate" off for that conversation; save
 * unsaved work (decline when it cannot be saved, so nothing is lost);
 * go to the route; select the object where its page shows one at a
 * time; then highlight or select rows and report what was found. A
 * quiet toast names the agent and what it did. The collaborators are
 * passed in, so the order is tested without a browser.
 */

import type { UiAck, UiAckDetail, UiAckStatus, UiAction, UiObjectRef } from '@/api/uiControlTypes'
import { actionRoute, toastText, type UiRoute } from './routes'

export interface RunnerDeps {
  windowId:  string
  allows:    (conversationId: number) => boolean
  flush:     () => Promise<boolean>
  go:        (route: UiRoute) => Promise<void>
  focus:     (ref: UiObjectRef) => Promise<void>
  highlight: (ref: UiObjectRef, action: UiAction) => Promise<boolean | null>
  select:    (module: string, ids: number[]) => Promise<number | null>
  notify:    (text: string) => void
}

function answer(action: UiAction, status: UiAckStatus, detail: UiAckDetail = {}): UiAck {
  return { op: 'ui.ack', action_id: action.action_id, status, detail }
}

/**
 * Run an action; null when it is not for this window (no answer).
 */
export async function runAction(action: UiAction, deps: RunnerDeps): Promise<UiAck | null> {
  if (!action || action.window !== deps.windowId) {
    return null
  }

  if (!deps.allows(action.conversation_id)) {
    return answer(action, 'declined', { reason: 'switched_off' })
  }

  const route = actionRoute(action)

  if (!route) {
    return answer(action, 'failed', { reason: 'unsupported' })
  }

  if (!(await deps.flush())) {
    deps.notify(`${action.agent?.name || 'An agent'} wanted to move this window; unsaved changes could not be saved, so it stayed`)

    return answer(action, 'failed', { reason: 'unsaved_work' })
  }

  try {
    await deps.go(route)

    if (action.ref) {
      await deps.focus(action.ref)
    }

    const detail = await follow(action, deps)

    deps.notify(toastText(action))

    return answer(action, 'done', detail)
  } catch {
    return answer(action, 'failed', { reason: 'not_shown' })
  }
}

async function follow(action: UiAction, deps: RunnerDeps): Promise<UiAckDetail> {
  if (action.action === 'highlight' && action.ref && action.highlight) {
    const found = await deps.highlight(action.ref, action)

    return found === null ? {} : { found }
  }

  if (action.action === 'select' && action.module && action.refs) {
    const matched = await deps.select(action.module, action.refs.map((ref) => ref.id))

    return matched === null ? {} : { matched }
  }

  return {}
}

/**
 * The key a view matches a highlight with (`note:4`, `flow:812`).
 */
export function markKey(ref: Pick<UiObjectRef, 'kind' | 'id'>): string {
  return `${ref.kind}:${ref.id}`
}
