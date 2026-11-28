/**
 * Draft title and body of the open note, saved shortly after typing
 * stops. The draft adopts the stored note when it changes elsewhere (an
 * agent, another window, a restored revision) only while there are no
 * unsaved edits, so nothing typed is ever overwritten. Switching notes or
 * leaving the page saves pending edits first, and so does an agent
 * moving the window (`registerUnsaved`).
 */

import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { Note } from '@/api/notesTypes'
import { useNotesStore } from '@/stores/notes'
import { registerUnsaved } from '@/utils/uiControl/unsaved'

const DELAY_MS = 700

export type SaveState = 'idle' | 'saving' | 'saved' | 'error'

export function useNoteAutosave() {
  const store = useNotesStore()

  const title = ref<string>('')
  const body = ref<string>('')
  const state = ref<SaveState>('idle')
  const savedAt = ref<number>(0)
  const synced = ref<{ id: number; title: string; body: string } | null>(null)

  let timer: number | undefined

  const dirty = computed<boolean>(() => Boolean(synced.value && (title.value !== synced.value.title || body.value !== synced.value.body)))

  function adopt(note: Note | null): void {
    synced.value = note ? { id: note.id, title: note.title, body: note.body } : null
    title.value = note?.title ?? ''
    body.value = note?.body ?? ''
  }

  async function save(): Promise<void> {
    window.clearTimeout(timer)

    const base = synced.value

    if (!base || !dirty.value) {
      return
    }

    const next = { title: title.value.trim() || 'Untitled', body: body.value }

    state.value = 'saving'

    try {
      await store.update(base.id, { title: next.title, body: next.body })

      if (synced.value?.id === base.id) {
        synced.value = { id: base.id, title: title.value.trim() ? title.value : next.title, body: next.body }
      }

      state.value = 'saved'
      savedAt.value = Date.now()
    } catch {
      state.value = 'error'
    }
  }

  /**
   * Save now (Ctrl/Cmd+S): pending edits are written at once, and with
   * nothing pending the state still confirms that the note is saved.
   */
  async function saveNow(): Promise<void> {
    if (dirty.value) {
      await save()
    } else if (synced.value) {
      state.value = 'saved'
      savedAt.value = Date.now()
    }
  }

  function schedule(): void {
    window.clearTimeout(timer)
    timer = window.setTimeout(() => void save(), DELAY_MS)
  }

  watch([title, body], () => {
    if (dirty.value) {
      state.value = 'idle'
      schedule()
    }
  })

  watch(() => store.active, async (note, previous) => {
    if (previous && note?.id !== previous.id && dirty.value) {
      await save()
    }

    if (!note || note.id !== synced.value?.id || !dirty.value) {
      adopt(note)
    }
  }, { immediate: true })

  const unregister = registerUnsaved(async () => {
    await save()

    return !dirty.value || state.value === 'saved'
  })

  onBeforeUnmount(() => {
    unregister()
    void save()
  })

  return { title, body, state, savedAt, dirty, save, saveNow }
}
