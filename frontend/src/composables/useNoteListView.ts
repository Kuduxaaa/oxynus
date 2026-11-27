/**
 * What the notes list shows: the store's notes after the client-side
 * filters (open tasks, written by an agent), in the chosen order, with
 * pinned notes as their own group. The sort is a UI preference; the
 * filters live in the store with the backend ones.
 */

import { computed } from 'vue'
import { useLocalStorage } from '@vueuse/core'
import type { NoteSummary } from '@/api/notesTypes'
import { useNotesStore } from '@/stores/notes'
import { filterNotes, groupNotes, NOTE_SORTS, sortNotes, type NoteSort } from '@/utils/notes/listView'

const SORTS = NOTE_SORTS.map((item) => item.value)

const stored = useLocalStorage<NoteSort>('phantom.notes.sort', 'updated')

export function useNoteListView() {
  const notes = useNotesStore()

  const sort = computed<NoteSort>({
    get: () => (SORTS.includes(stored.value) ? stored.value : 'updated'),
    set: (value) => (stored.value = value),
  })

  const visible = computed<NoteSummary[]>(() => sortNotes(filterNotes(notes.notes, notes.filter), sort.value))
  const groups = computed(() => groupNotes(visible.value))
  const ordered = computed<NoteSummary[]>(() => [...groups.value.pinned, ...groups.value.rest])

  const activeFilters = computed<number>(() => [
    notes.filter.pinned,
    notes.filter.archived,
    notes.filter.template !== null,
    notes.filter.openTasks,
    notes.filter.agent,
  ].filter(Boolean).length + notes.filter.tags.length)

  function clearFilters(): void {
    Object.assign(notes.filter, { tags: [], template: null, pinned: false, archived: false, openTasks: false, agent: false })
  }

  return { sort, visible, groups, ordered, activeFilters, clearFilters }
}
