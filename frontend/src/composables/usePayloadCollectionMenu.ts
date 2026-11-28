/**
 * Runs the actions of a payload collection's menu (`collectionMenu`),
 * the same for its sidebar row and the open collection's ⋯ menu. Rename
 * and delete happen where the menu was opened, so they go back to it
 * through `start`.
 */

import type { PayloadCollection } from '@/api/payloadTypes'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { usePayloadActions } from '@/composables/usePayloadActions'
import { usePayloadsStore } from '@/stores/payloads'
import { exportOf, type CollectionAction, type PayloadExport } from '@/utils/menus/payloads'
import { exportUrl } from '@/utils/payloads'

export function usePayloadCollectionMenu() {
  const store = usePayloadsStore()
  const actions = usePayloadActions()
  const menu = useObjectMenu()

  /**
   * Download a collection in one of the export formats.
   */
  function download(collection: PayloadCollection, format: PayloadExport): void {
    const link = document.createElement('a')

    link.href = exportUrl(store.requireVault(), collection.id, format.format, format.separator ?? 'newline')
    link.download = ''
    link.click()
  }

  function run(collection: PayloadCollection, action: CollectionAction, start: (step: 'rename' | 'delete') => void): void {
    const format = exportOf(action)

    if (format) {
      download(collection, format)

      return
    }

    switch (action) {
      case 'open':       void store.open(collection.id); break
      case 'rename':     start('rename'); break
      case 'dup:same':   void actions.duplicate(collection, 'same'); break
      case 'dup:vault':  void actions.duplicate(collection, 'vault'); break
      case 'dup:global': void actions.duplicate(collection, 'global'); break
      case 'link':       void menu.copyLink('payloads', collection.id); break
      case 'attach':     menu.attach('payload_collection', collection.id, collection.name); break
      case 'archive':    void actions.archive(collection, true); break
      case 'restore':    void actions.archive(collection, false); break
      case 'delete':     start('delete'); break
    }
  }

  return { run, download, actions }
}
