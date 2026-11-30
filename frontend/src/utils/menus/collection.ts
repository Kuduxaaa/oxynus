/**
 * The menus of request collections: a collection row (rename, export,
 * delete, confirmed in the row) and a request definition row (open it
 * as a Repeater tab, rename, move, copy the raw request, remove).
 */

import type { CollectionItem } from '@/api/collectionTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type CollectionRowAction = 'rename' | 'export' | 'delete'

export type CollectionItemAction = 'open' | 'rename' | 'up' | 'down' | 'copy' | 'remove'

export function requestCollectionMenu(): MenuItem<CollectionRowAction>[] {
  return grouped<CollectionRowAction>(
    [{ id: 'rename', label: t('menus.requestCollection.rename'), icon: 'decoder', handoff: true }],
    [{ id: 'export', label: t('menus.requestCollection.export'), icon: 'download' }],
    [{ id: 'delete', label: t('menus.requestCollection.delete'), icon: 'trash', danger: true, handoff: true }],
  )
}

export function collectionItemMenu(item: CollectionItem, count: number): MenuItem<CollectionItemAction>[] {
  return grouped<CollectionItemAction>(
    [
      { id: 'open', label: t('menus.collectionItem.open'), icon: 'refresh', shortcut: 'Enter' },
      { id: 'rename', label: t('menus.collectionItem.rename'), icon: 'decoder', handoff: true },
    ],
    [
      { id: 'up', label: t('menus.collectionItem.moveUp'), disabled: item.position === 0 },
      { id: 'down', label: t('menus.collectionItem.moveDown'), disabled: item.position >= count - 1 },
    ],
    [{ id: 'copy', label: t('menus.collectionItem.copy'), icon: 'copy' }],
    [{ id: 'remove', label: t('menus.collectionItem.remove'), icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}
