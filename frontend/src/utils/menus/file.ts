/**
 * The menu of a file in the File Explorer: open, open a Markdown note in
 * Notes, rename, bookmark, duplicate, download, copy its id or checksum,
 * archive, and move to the trash; in the trash, restore or delete for
 * good (confirmed in the row).
 */

import type { VaultFile } from '@/api/fileTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type FileAction =
  | 'open' | 'notes' | 'rename' | 'pin' | 'unpin' | 'duplicate' | 'download' | 'copyId' | 'copyHash'
  | 'archive' | 'unarchive' | 'trash' | 'restore' | 'purge'

export function fileMenu(file: VaultFile): MenuItem<FileAction>[] {
  if (file.state === 'trashed') {
    return grouped<FileAction>(
      [{ id: 'restore', label: t('menus.file.restore'), icon: 'undo' }],
      [{ id: 'purge', label: t('menus.file.purge'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
    )
  }

  return grouped<FileAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'file', shortcut: '↵' },
      file.note_id !== null && { id: 'notes', label: t('menus.file.openInNotes'), icon: 'note' },
    ],
    [
      { id: 'rename', label: t('menus.file.rename'), icon: 'decoder', shortcut: 'F2' },
      file.pinned ? { id: 'unpin', label: t('menus.file.unpin'), icon: 'star' } : { id: 'pin', label: t('menus.file.pin'), icon: 'star' },
      { id: 'duplicate', label: t('menus.file.duplicate'), icon: 'copy' },
      { id: 'download', label: t('menus.file.download'), icon: 'download' },
    ],
    [
      { id: 'copyId', label: t('menus.file.copyId'), icon: 'copy' },
      { id: 'copyHash', label: t('menus.file.copyHash'), icon: 'shield' },
    ],
    [
      file.state === 'archived'
        ? { id: 'unarchive', label: t('menus.file.unarchive'), icon: 'archive' }
        : { id: 'archive', label: t('menus.file.archive'), icon: 'archive' },
      { id: 'trash', label: t('menus.file.trash'), icon: 'trash', danger: true, shortcut: 'Del' },
    ],
  )
}
