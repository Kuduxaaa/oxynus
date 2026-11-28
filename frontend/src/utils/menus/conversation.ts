/**
 * The menu of an agent conversation in the Agent sidebar: open, rename,
 * pin, pause or resume context sharing, and archive or restore. The
 * Bridge has no delete for conversations; archive is how one leaves the
 * list. The menu in a conversation's header (`header`) leaves out Open
 * and sharing: the conversation is open and Sharing has its own chip.
 */

import type { Conversation } from '@/api/bridgeTypes'
import { grouped, type MenuItem } from './types'

export type ConversationAction = 'open' | 'rename' | 'pin' | 'share' | 'archive'

export function conversationMenu(conversation: Conversation, header = false): MenuItem<ConversationAction>[] {
  const share: MenuItem<ConversationAction> = conversation.share_context
    ? { id: 'share', label: 'Pause context sharing', icon: 'lock' }
    : { id: 'share', label: 'Share this view again', icon: 'eye' }

  return grouped<ConversationAction>(
    [
      !header && { id: 'open', label: 'Open', icon: 'agent', shortcut: '↵' },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: header ? undefined : 'F2', handoff: true },
      { id: 'pin', label: conversation.pinned ? 'Unpin' : 'Pin', icon: 'star' },
      !header && share,
    ],
    [{ id: 'archive', label: conversation.archived_at ? 'Restore' : 'Archive', icon: 'archive' }],
  )
}
