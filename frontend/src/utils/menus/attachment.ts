/**
 * The menu of an evidence file on a finding or report: open the file,
 * download the pinned revision, pin the current version when the file
 * changed, edit the note, copy the SHA-256 that was evidence, detach.
 * A file deleted for good keeps only what can still be done.
 */

import type { FileAttachment } from '@/api/fileTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type AttachmentAction = 'open' | 'object' | 'download' | 'repin' | 'note' | 'copyHash' | 'detach'

export function attachmentMenu(item: FileAttachment, editable = true): MenuItem<AttachmentAction>[] {
  return grouped<AttachmentAction>(
    [
      item.file_exists && { id: 'open', label: t('menus.attachment.openFile'), icon: 'file', shortcut: '↵' },
      item.file_exists && item.revision !== null && { id: 'download', label: t('menus.attachment.download'), icon: 'download' },
    ],
    [
      editable && item.file_exists && item.changed && { id: 'repin', label: t('menus.attachment.repin'), icon: 'refresh' },
      editable && { id: 'note', label: t('menus.attachment.note'), icon: 'decoder' },
      { id: 'copyHash', label: t('menus.attachment.copyHash'), icon: 'shield' },
    ],
    [editable && { id: 'detach', label: t('menus.attachment.detach'), icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}

/**
 * The menu of a finding or report in a file's Attached to: open it, pin
 * the file's current version when it changed, copy the SHA-256 that was
 * evidence, detach.
 */
export function attachedToMenu(item: FileAttachment, editable = true): MenuItem<AttachmentAction>[] {
  return grouped<AttachmentAction>(
    [{ id: 'object', label: item.kind === 'finding' ? t('menus.attachment.openFinding') : t('menus.attachment.openReport'), icon: item.kind === 'finding' ? 'shield' : 'file', shortcut: '↵' }],
    [
      editable && item.changed && { id: 'repin', label: t('menus.attachment.repin'), icon: 'refresh' },
      { id: 'copyHash', label: t('menus.attachment.copyHash'), icon: 'shield' },
    ],
    [editable && { id: 'detach', label: t('menus.attachment.detach'), icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}
