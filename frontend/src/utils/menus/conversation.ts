/**
 * The menu of an agent conversation in the Agent sidebar: open, rename,
 * pin, pause or resume context sharing, and archive or restore. The
 * Bridge has no delete for conversations; archive is how one leaves the
 * list. The menu in a conversation's header (`header`) leaves out Open
 * and sharing: the conversation is open and Sharing has its own chip.
 */

import { t } from '@/i18n'
import type { Conversation } from '@/api/bridgeTypes'
import { grouped, type MenuItem } from './types'

export type ConversationAction = 'open' | 'rename' | 'pin' | 'share' | 'archive'

export function conversationMenu(conversation: Conversation, header = false): MenuItem<ConversationAction>[] {
  const share: MenuItem<ConversationAction> = conversation.share_context
    ? { id: 'share', label: t('menus.conversation.pauseSharing'), icon: 'lock' }
    : { id: 'share', label: t('menus.conversation.shareAgain'), icon: 'eye' }

  return grouped<ConversationAction>(
    [
      !header && { id: 'open', label: t('menus.common.open'), icon: 'agent', shortcut: '↵' },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: header ? undefined : 'F2', handoff: true },
      { id: 'pin', label: conversation.pinned ? t('menus.common.unpin') : t('menus.common.pin'), icon: 'star' },
      !header && share,
    ],
    [{ id: 'archive', label: conversation.archived_at ? t('menus.common.restore') : t('menus.common.archive'), icon: 'archive' }],
  )
}
