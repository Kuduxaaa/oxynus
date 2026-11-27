/**
 * Autosaved note of one annotated object (a flow by default): the draft follows the stored note when the
 * flow changes, saves a short pause after typing stops, and reports
 * `saving` / `saved` / `error` for a quiet indicator. A pending save is
 * flushed before the panel moves to another flow, so nothing typed is
 * lost.
 */

import { onBeforeUnmount, ref, watch, type Ref } from 'vue'
import type { AnnotationKind } from '@/api/annotationTypes'
import { useAnnotationsStore } from '@/stores/annotations'

export const NOTE_LIMIT = 4000

const SAVE_DELAY_MS = 700

export type NoteState = 'idle' | 'saving' | 'saved' | 'error'

export function useNoteDraft(flowId: Ref<number | null>, stored: Ref<string | null | undefined>, kind: AnnotationKind = 'flow') {
  const annotations = useAnnotationsStore()

  const draft = ref<string>(stored.value ?? '')
  const state = ref<NoteState>('idle')

  let timer: number | null = null
  let pending: { id: number; text: string } | null = null

  async function flush(): Promise<void> {
    if (timer !== null) {
      window.clearTimeout(timer)
      timer = null
    }

    const job = pending

    pending = null

    if (!job) {
      return
    }

    state.value = 'saving'

    try {
      await annotations.saveNote(job.id, job.text, kind)
      state.value = 'saved'
    } catch {
      state.value = 'error'
    }
  }

  function edit(text: string): void {
    draft.value = text.slice(0, NOTE_LIMIT)

    if (flowId.value === null) {
      return
    }

    pending = { id: flowId.value, text: draft.value }
    state.value = 'idle'

    if (timer !== null) {
      window.clearTimeout(timer)
    }

    timer = window.setTimeout(() => void flush(), SAVE_DELAY_MS)
  }

  watch(flowId, () => {
    void flush()
    draft.value = stored.value ?? ''
    state.value = 'idle'
  })

  watch(stored, (value) => {
    if (!pending) {
      draft.value = value ?? ''
    }
  })

  onBeforeUnmount(() => void flush())

  return { draft, state, edit, flush }
}
