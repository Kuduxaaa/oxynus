/**
 * Rename, recolour and delete one tag, shared by the tag manager rows and
 * the tag page. Each change is saved on the backend at once and reported
 * with a toast; `busy` covers the request in flight.
 */

import { nextTick, ref, type Ref } from 'vue'
import type { Tag, TagColor } from '@/api/annotationTypes'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'

export function useTagEditing(tag: Ref<Tag>, field?: Ref<HTMLInputElement | null>) {
  const annotations = useAnnotationsStore()
  const ui = useUiStore()

  const renaming = ref<boolean>(false)
  const name = ref<string>('')
  const picking = ref<boolean>(false)
  const confirming = ref<boolean>(false)
  const busy = ref<boolean>(false)

  async function act(action: () => Promise<unknown>, message: string): Promise<boolean> {
    busy.value = true

    try {
      await action()
      ui.notify(message)

      return true
    } catch (error) {
      ui.fail(error)

      return false
    } finally {
      busy.value = false
    }
  }

  function startRename(): void {
    name.value = tag.value.name
    renaming.value = true
    void nextTick(() => field?.value?.select())
  }

  async function rename(): Promise<void> {
    const next = name.value.trim()

    if (!next || next === tag.value.name) {
      renaming.value = false

      return
    }

    if (await act(() => annotations.updateTag(tag.value.id, { name: next }), `Renamed to ${next}`)) {
      renaming.value = false
    }
  }

  async function recolor(color: TagColor): Promise<void> {
    picking.value = false

    if (color !== tag.value.color) {
      await act(() => annotations.updateTag(tag.value.id, { color }), `${tag.value.name} is now ${color}`)
    }
  }

  function remove(): Promise<boolean> {
    return act(() => annotations.deleteTag(tag.value.id), `Tag ${tag.value.name} deleted`)
  }

  return { renaming, name, picking, confirming, busy, startRename, rename, recolor, remove }
}
