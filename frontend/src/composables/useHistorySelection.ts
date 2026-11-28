/**
 * Selection of the HTTP history and its keyboard shortcuts.
 *
 * A plain click selects one request and opens it in the request panel;
 * Ctrl/Cmd+click and Shift+click build a multi-selection for batch
 * actions. Outside text fields, `B` bookmarks (or un-bookmarks) the
 * selection, `T` opens the tag popover (the panel's for one request, the
 * bulk bar's for several), Delete or Backspace asks to delete the
 * selection (confirmed in place) and `Esc` clears a multi-selection.
 * An agent may select rows too (`ui_select`): only the rows shown, the
 * first one opened and scrolled into view; nothing else happens.
 */

import { computed, ref, watch, type Ref } from 'vue'
import { useAnnotationsStore } from '@/stores/annotations'
import { useFlowDeleteStore } from '@/stores/flowDelete'
import { useProxyStore } from '@/stores/proxy'
import { useUiControlStore } from '@/stores/uiControl'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'
import { selectRows, type SelectMode } from '@/utils/rowSelection'

/**
 * Whether a key event comes from a field where letters are typed.
 */
export function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null

  return Boolean(element && (element.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(element.tagName)))
}

export function useHistorySelection(rows: Ref<ProxyEntry[]>) {
  const proxy = useProxyStore()
  const annotations = useAnnotationsStore()
  const flowDelete = useFlowDeleteStore()
  const ui = useUiStore()
  const control = useUiControlStore()

  const ids = ref<Set<number>>(new Set())
  const anchor = ref<number | null>(null)
  const panelTags = ref<boolean>(false)
  const bulkTags = ref<boolean>(false)

  const selectedRows = computed<ProxyEntry[]>(() => rows.value.filter((row) => ids.value.has(row.id)))
  const multi = computed<boolean>(() => selectedRows.value.length > 1)

  /**
   * The rows a shortcut acts on: the multi-selection, or the open row.
   */
  const targets = computed<ProxyEntry[]>(() => {
    if (multi.value) {
      return selectedRows.value
    }

    const open = rows.value.find((row) => row.id === proxy.selectedId)

    return open ? [open] : []
  })

  function select(entry: ProxyEntry, mode: SelectMode, ordered: number[]): void {
    ids.value = selectRows(ids.value, ordered, entry.id, anchor.value, mode)

    if (mode !== 'range') {
      anchor.value = entry.id
    }

    proxy.select(entry.id).catch(ui.fail)
  }

  function clear(): void {
    ids.value = proxy.selectedId === null ? new Set() : new Set([proxy.selectedId])
  }

  function bookmark(): void {
    const list = targets.value

    if (list.length) {
      annotations.bookmark(list.map((row) => row.id), !list.every((row) => row.bookmarked)).catch(ui.fail)
    }
  }

  function openTags(): void {
    if (multi.value) {
      bulkTags.value = true
    } else if (targets.value.length) {
      panelTags.value = true
    }
  }

  function onKeydown(event: KeyboardEvent): boolean {
    if (isTyping(event.target) || event.ctrlKey || event.metaKey || event.altKey) {
      return false
    }

    const key = event.key.toLowerCase()

    if (key === 'b') {
      bookmark()
    } else if (key === 't') {
      openTags()
    } else if ((event.key === 'Delete' || event.key === 'Backspace') && targets.value.length) {
      flowDelete.ask(targets.value.map((row) => row.id))
    } else if (event.key === 'Escape' && multi.value) {
      clear()
    } else {
      return false
    }

    event.preventDefault()

    return true
  }

  watch(
    () => proxy.selectedId,
    (id) => {
      if (id === null) {
        ids.value = new Set()
      } else if (!ids.value.has(id)) {
        ids.value = new Set([id])
      }
    },
  )

  let agentTick = 0

  watch(
    () => [control.selection, rows.value] as const,
    ([request, shownRows]) => {
      if (!request || request.module !== 'history' || request.tick === agentTick) {
        return
      }

      const shown = new Set(shownRows.map((row) => row.id))
      const picked = request.ids.filter((id) => shown.has(id))

      if (!picked.length) {
        return
      }

      agentTick = request.tick
      ids.value = new Set(picked)
      anchor.value = picked[0]!
      control.applied(request.tick, picked.length)
      proxy.select(picked[0]!).catch(ui.fail)
    },
    { immediate: true },
  )

  return { ids, selectedRows, multi, panelTags, bulkTags, select, clear, onKeydown }
}
