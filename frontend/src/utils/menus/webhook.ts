/**
 * The menu of a webhook: show deliveries, send a ping, turn it on or
 * off, rotate the secret, delete.
 */

import type { Webhook } from '@/api/webhookTypes'
import { grouped, type MenuItem } from './types'

export type WebhookAction = 'deliveries' | 'ping' | 'enable' | 'disable' | 'rotate' | 'delete'

export function webhookMenu(webhook: Webhook): MenuItem<WebhookAction>[] {
  return grouped<WebhookAction>(
    [
      { id: 'deliveries', label: 'Deliveries', icon: 'list' },
      { id: 'ping', label: 'Send a ping', icon: 'send' },
    ],
    [
      webhook.enabled ? { id: 'disable', label: 'Turn off', icon: 'pause' } : { id: 'enable', label: 'Turn on', icon: 'play' },
      { id: 'rotate', label: 'New secret', icon: 'key' },
    ],
    [{ id: 'delete', label: 'Delete', icon: 'trash', danger: true }],
  )
}
