/**
 * What a message to a model provider shares, decided before it is sent:
 * the first message of a conversation always shows what will be shared
 * and needs a confirmation; a message attaching sensitive references
 * (captured traffic, WebSocket frames, Repeater sends, files) needs its
 * own approval. References are sent as ids only, never content.
 */

import type { AgentRead } from '@/api/connectionsTypes'
import type { BridgeRef, Conversation } from '@/api/bridgeTypes'

export const SENSITIVE_KINDS = ['flow', 'ws_session', 'ws_frame', 'repeater_send', 'file']

/**
 * Whether the agent is a model provider Phantom calls itself.
 */
export function isProviderAgent(agent: AgentRead | undefined | null): boolean {
  return Boolean(agent && agent.connection_type === 'provider' && agent.provider)
}

/**
 * The sensitive references among some.
 */
export function sensitiveRefs(refs: BridgeRef[]): BridgeRef[] {
  return refs.filter((ref) => SENSITIVE_KINDS.includes(ref.kind))
}

/**
 * Why a send to a provider must be confirmed first, if it must.
 */
export function confirmReason(conversation: Conversation | null, refs: BridgeRef[]): 'first' | 'sensitive' | null {
  if (!conversation || !conversation.sharing_confirmed_at) {
    return 'first'
  }

  return sensitiveRefs(refs).length ? 'sensitive' : null
}
