/**
 * Draft title and body of the open report section, saved shortly after
 * typing stops (only the fields that changed). The draft adopts the
 * stored section when it changes elsewhere (an agent, another window, a
 * refresh from the finding) only while nothing is unsaved, so typed text
 * is never overwritten. Leaving the section saves pending edits first,
 * and so does an agent moving the window (`registerUnsaved`). A save
 * over a version saved elsewhere meanwhile stops and asks: keep mine
 * (the other version stays in the section history) or load theirs.
 */

import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import type { ReportSection, SectionUpdate } from '@/api/reportTypes'
import { ApiError } from '@/api/http'
import type { SaveState } from '@/composables/useNoteAutosave'
import { useReportsStore } from '@/stores/reports'
import { registerUnsaved } from '@/utils/uiControl/unsaved'

const DELAY_MS = 700

export function useSectionAutosave(section: Ref<ReportSection>, locked: Ref<boolean>) {
  const store = useReportsStore()

  const title = ref<string>(section.value.title)
  const body = ref<string>(section.value.body)
  const state = ref<SaveState>('idle')
  const savedAt = ref<number>(0)
  const problem = ref<string>('')
  const synced = ref<{ title: string; body: string }>({ title: section.value.title, body: section.value.body })
  const base = ref<string | null>(section.value.updated_at ?? null)
  const conflict = ref<{ actor: string | null } | null>(null)

  let timer: number | undefined

  const dirty = computed<boolean>(() => title.value !== synced.value.title || body.value !== synced.value.body)

  function changes(): SectionUpdate {
    const input: SectionUpdate = {}
    const name = title.value.trim()

    if (name && name !== synced.value.title) {
      input.title = name
    }

    if (body.value !== synced.value.body) {
      input.body = body.value
    }

    return input
  }

  async function save(resolve = false): Promise<void> {
    window.clearTimeout(timer)

    const input = changes()

    if (locked.value || !Object.keys(input).length || (conflict.value && !resolve)) {
      return
    }

    const id = section.value.id

    state.value = 'saving'

    try {
      const saved = await store.updateSection(id, resolve ? { ...input, resolve_conflict: true } : { ...input, base_updated_at: base.value })

      base.value = saved.updated_at ?? null
      conflict.value = null

      synced.value = { title: input.title !== undefined ? saved.title : synced.value.title, body: input.body !== undefined ? saved.body : synced.value.body }

      if (!title.value.trim()) {
        synced.value = { ...synced.value, title: title.value }
      }

      state.value = 'saved'
      savedAt.value = Date.now()
      problem.value = ''
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409 && (failure.details as { reason?: string } | null)?.reason === 'stale') {
        conflict.value = { actor: (failure.details as { actor?: string }).actor ?? null }
        state.value = 'conflict'

        return
      }

      state.value = 'error'
      problem.value = failure instanceof Error ? failure.message : String(failure)
    }
  }

  /**
   * Keep my edits; the version saved elsewhere stays in the history.
   */
  async function keepMine(): Promise<void> {
    await save(true)
  }

  /**
   * Drop my unsaved edits and show the stored section.
   */
  function loadTheirs(): void {
    synced.value = { title: section.value.title, body: section.value.body }
    title.value = section.value.title
    body.value = section.value.body
    base.value = section.value.updated_at ?? null
    conflict.value = null
    state.value = 'idle'
  }

  /**
   * Save now (Ctrl/Cmd+S); with nothing pending the state still
   * confirms that the section is saved.
   */
  async function saveNow(): Promise<void> {
    if (dirty.value) {
      await save()
    } else {
      state.value = 'saved'
      savedAt.value = Date.now()
    }
  }

  watch([title, body], () => {
    if (dirty.value && !locked.value) {
      state.value = 'idle'
      window.clearTimeout(timer)
      timer = window.setTimeout(() => void save(), DELAY_MS)
    }
  })

  watch(() => [section.value.title, section.value.body] as const, ([nextTitle, nextBody]) => {
    if (dirty.value) {
      return
    }

    synced.value = { title: nextTitle, body: nextBody }
    title.value = nextTitle
    body.value = nextBody
    base.value = section.value.updated_at ?? null
  })

  const unregister = registerUnsaved(async () => {
    await save()

    return !dirty.value || state.value === 'saved'
  })

  onBeforeUnmount(() => {
    unregister()
    void save()
  })

  return { title, body, state, savedAt, dirty, problem, conflict, save, saveNow, keepMine, loadTheirs }
}
