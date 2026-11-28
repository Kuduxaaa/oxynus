/**
 * What an approval card shows: the operation in the agent's words, what
 * it touches, the grant it relies on in plain words, and whether the
 * user can still decide (`docs/agents/bridge-protocol.md#approvals`).
 */

import type { Approval, ApprovalState, BridgeRef } from '@/api/bridgeTypes'
import { RESOURCE_LABELS, type ResourceKey } from '@/utils/connections/grants'

export interface ApprovalCard {
  id:         number
  operation:  string
  resources:  BridgeRef[]
  grant:      string | null
  reason:     string | null
  state:      ApprovalState
  stateLabel: string
  actionable: boolean
  expires:    string | null
  note:       string | null
}

const STATE_LABELS: Record<ApprovalState, string> = {
  pending:  'Waiting for you',
  approved: 'Approved',
  denied:   'Denied',
  expired:  'Expired',
}

const ACTION_LABELS: Record<string, string> = {
  read:    'read',
  create:  'create',
  update:  'change',
  delete:  'delete',
  export:  'export',
  execute: 'run',
}

/**
 * A grant (`testing.execute`) in words: "Active testing · run".
 */
export function grantLabel(grant: string | null): string | null {
  if (!grant) {
    return null
  }

  const [resource, action] = grant.split('.')
  const label = RESOURCE_LABELS[resource as ResourceKey]?.label ?? resource

  return action ? `${label} · ${ACTION_LABELS[action] ?? action}` : label ?? grant
}

/**
 * Time left before a pending request expires, in short words.
 */
export function expiresIn(expiresAt: string | null, now: number): string | null {
  if (!expiresAt) {
    return null
  }

  const seconds = Math.round((Date.parse(expiresAt) - now) / 1000)

  if (Number.isNaN(seconds)) {
    return null
  }

  if (seconds <= 0) {
    return 'expiring'
  }

  if (seconds < 90) {
    return `expires in ${seconds} s`
  }

  const minutes = Math.round(seconds / 60)

  return minutes < 90 ? `expires in ${minutes} min` : `expires in ${Math.round(minutes / 60)} h`
}

/**
 * The card of an approval request.
 *
 * Args:
 *     approval: The request as the Bridge returns it.
 *     now: Current time in milliseconds.
 */
export function approvalCard(approval: Approval, now: number = Date.now()): ApprovalCard {
  const pending = approval.state === 'pending'

  return {
    id:         approval.id,
    operation:  approval.operation,
    resources:  approval.resources,
    grant:      grantLabel(approval.grant),
    reason:     approval.reason?.trim() || null,
    state:      approval.state,
    stateLabel: STATE_LABELS[approval.state],
    actionable: pending,
    expires:    pending ? expiresIn(approval.expires_at, now) : null,
    note:       approval.note?.trim() || null,
  }
}

/**
 * What a request would change: the call's arguments when the reason is
 * a provider's "<agent> asks to run <tool> with <json>", the reason in
 * words otherwise.
 */
export function approvalChange(reason: string | null): { args: string | null; text: string | null } {
  if (!reason) {
    return { args: null, text: null }
  }

  const match = /\sasks to run \S+ with (\{[\s\S]*\})\s*$/.exec(reason)

  if (match && match[1] !== '{}') {
    return { args: match[1]!, text: null }
  }

  return { args: null, text: match ? null : reason }
}
