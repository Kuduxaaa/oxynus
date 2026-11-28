/**
 * The menus of the payload library, built once: a collection's menu
 * (its sidebar row's right-click menu and the ⋯ menu of the open
 * collection) and the menu of payloads in the open collection. The
 * export formats are listed here for the Export button too.
 */

import type { PayloadCollection, PayloadFormat, PayloadSeparator } from '@/api/payloadTypes'
import { grouped, type MenuItem } from './types'

export interface PayloadExport {
  key:        string
  label:      string
  format:     PayloadFormat
  separator?: PayloadSeparator
}

export const PAYLOAD_EXPORTS: PayloadExport[] = [
  { key: 'lines', label: 'Text, one per line',    format: 'txt', separator: 'newline' },
  { key: 'comma', label: 'Text, comma separated', format: 'txt', separator: 'comma' },
  { key: 'tab',   label: 'Text, tab separated',   format: 'txt', separator: 'tab' },
  { key: 'json',  label: 'JSON (re-importable)',  format: 'json' },
  { key: 'csv',   label: 'CSV with sources',      format: 'csv', separator: 'comma' },
]

export type CollectionAction =
  | 'open' | 'rename' | 'duplicate' | 'dup:same' | 'dup:vault' | 'dup:global' | 'export' | `export:${string}`
  | 'link' | 'attach' | 'archive' | 'restore' | 'delete'

/**
 * The actions of a collection. `row` adds open and rename, which the
 * open collection's own header already offers.
 */
export function collectionMenu(collection: PayloadCollection, row: boolean): MenuItem<CollectionAction>[] {
  const duplicate: MenuItem<CollectionAction>[] = [
    { id: 'dup:same', label: 'Next to this one' },
    collection.scope === 'global' ? { id: 'dup:vault', label: 'Into this vault' } : { id: 'dup:global', label: 'Into the global library' },
  ]

  return grouped<CollectionAction>(
    [
      row && { id: 'open', label: 'Open', icon: 'payload', shortcut: '↵' },
      row && { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', handoff: true },
      { id: 'duplicate', label: 'Duplicate', icon: 'copy', children: duplicate },
      { id: 'export', label: 'Export', icon: 'download', disabled: !collection.item_count, children: PAYLOAD_EXPORTS.map((item) => ({ id: `export:${item.key}` as const, label: item.label })) },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [
      collection.archived ? { id: 'restore', label: 'Restore', icon: 'archive' } : { id: 'archive', label: 'Archive', icon: 'archive' },
      { id: 'delete', label: 'Delete collection…', icon: 'trash', danger: true, shortcut: row ? 'Del' : undefined, handoff: true },
    ],
  )
}

/**
 * The export a menu id asks for.
 */
export function exportOf(action: string): PayloadExport | undefined {
  return action.startsWith('export:') ? PAYLOAD_EXPORTS.find((item) => `export:${item.key}` === action) : undefined
}

export type PayloadItemAction = 'edit' | 'copy' | 'all' | 'trim' | 'drop_empty' | 'dedupe' | 'delete'

/**
 * The actions on payloads of the open collection: the right-clicked one
 * (edit, copy) and the selection (`count` items). An archived
 * collection is read-only, so only copy and select remain.
 */
export function payloadItemMenu(count: number, readonly: boolean): MenuItem<PayloadItemAction>[] {
  const several = count > 1

  return grouped<PayloadItemAction>(
    [
      !readonly && { id: 'edit', label: 'Edit', icon: 'decoder', shortcut: 'Dbl', handoff: true },
      { id: 'copy', label: several ? `Copy ${count.toLocaleString()} values` : 'Copy value', icon: 'copy' },
      { id: 'all', label: 'Select all', icon: 'check', shortcut: 'Ctrl A' },
    ],
    readonly ? [] : [
      { id: 'trim', label: 'Trim whitespace', icon: 'decoder' },
      { id: 'drop_empty', label: 'Drop empty values', icon: 'filter' },
      { id: 'dedupe', label: 'Remove duplicates', icon: 'layers' },
    ],
    readonly ? [] : [
      { id: 'delete', label: several ? `Delete ${count.toLocaleString()} payloads` : 'Delete', icon: 'trash', danger: true, shortcut: 'Del' },
    ],
  )
}
