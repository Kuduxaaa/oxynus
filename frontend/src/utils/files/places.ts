/**
 * The places of the File Explorer and the list query each one asks for:
 * every active file, the pinned ones, the fifty changed last, those
 * outside any folder, the archive, the trash, or one folder.
 */

import type { FileQuery, FileSort } from '@/api/fileTypes'

export type FilePlace = 'all' | 'pinned' | 'recent' | 'unfiled' | 'archived' | 'trash' | number

const PAGE = 200

/**
 * The list query of a place.
 */
export function placeQuery(place: FilePlace, search: string, sort: FileSort, order: 'asc' | 'desc'): FileQuery {
  const base: FileQuery = { search: search.trim() || undefined, sort, order, limit: PAGE }

  switch (place) {
    case 'all':      return base
    case 'pinned':   return { ...base, pinned: true }
    case 'recent':   return { ...base, sort: 'updated', order: 'desc', limit: 50 }
    case 'unfiled':  return { ...base, unfiled: true }
    case 'archived': return { ...base, state: 'archived' }
    case 'trash':    return { ...base, state: 'trashed' }
    default:         return { ...base, folder_id: place }
  }
}
