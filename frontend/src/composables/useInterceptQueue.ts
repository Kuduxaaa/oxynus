/**
 * Actions on the Intercept queue: the selected item and its draft, the
 * edit it would send, forwarding, dropping, releasing everything, the
 * option switches and walking the queue.
 *
 * Calling it from a component also loads the queue and binds the pane's
 * shortcuts for that component's lifetime: Ctrl/⌘+Enter forwards,
 * Ctrl/⌘+Backspace drops, and ↑/↓ move the selection outside text fields.
 */

import { computed, onBeforeUnmount, onMounted } from 'vue'
import { buildEdit, useInterceptStore } from '@/stores/intercept'
import { useUiStore } from '@/stores/ui'

export type InterceptOptionKey = 'enabled' | 'requests' | 'responses' | 'in_scope_only' | 'block_out_of_scope'

/**
 * Create the queue actions and bind the keyboard shortcuts.
 */
export function useInterceptQueue() {
  const intercept = useInterceptStore()
  const ui = useUiStore()

  const detail = computed(() => (intercept.detail?.id === intercept.selectedId ? intercept.detail : null))

  const draft = computed<string>({
    get: () => (detail.value ? intercept.draftOf(detail.value) : ''),
    set: (value) => {
      if (detail.value) {
        intercept.setDraft(detail.value.id, value)
      }
    },
  })

  const check = computed(() => (detail.value ? buildEdit(detail.value, draft.value) : { edit: null, error: null }))

  const busy = computed<boolean>(() => Boolean(detail.value && intercept.busy.has(detail.value.id)))

  async function toggle(key: InterceptOptionKey): Promise<void> {
    if (!intercept.options) {
      return
    }

    try {
      await intercept.setOptions({ [key]: !intercept.options[key] })
    } catch (error) {
      ui.fail(error)
    }
  }

  async function forward(): Promise<void> {
    if (!detail.value || busy.value) {
      return
    }

    try {
      const edited = await intercept.forward(detail.value, draft.value)

      ui.notify(edited ? 'Forwarded with your edits' : 'Forwarded')
    } catch (error) {
      ui.fail(error)
    }
  }

  async function drop(): Promise<void> {
    if (!detail.value || busy.value) {
      return
    }

    try {
      await intercept.drop(detail.value.id)
      ui.notify('Dropped')
    } catch (error) {
      ui.fail(error)
    }
  }

  async function releaseAll(): Promise<void> {
    try {
      const released = await intercept.releaseAll()

      ui.notify(`Forwarded ${released} held ${released === 1 ? 'item' : 'items'}`)
    } catch (error) {
      ui.fail(error)
    }
  }

  function move(step: number): void {
    const index = intercept.held.findIndex((item) => item.id === intercept.selectedId)
    const next = intercept.held[Math.min(intercept.held.length - 1, Math.max(0, index + step))]

    if (next) {
      void intercept.select(next.id)
    }
  }

  function onKeydown(event: KeyboardEvent): void {
    const target = event.target as HTMLElement | null
    const typing = Boolean(target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)))
    const mod = event.ctrlKey || event.metaKey

    if (mod && event.key === 'Enter') {
      event.preventDefault()
      void forward()
    } else if (mod && event.key === 'Backspace') {
      event.preventDefault()
      void drop()
    } else if (!typing && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
      event.preventDefault()
      move(event.key === 'ArrowDown' ? 1 : -1)
    }
  }

  onMounted(() => {
    void intercept.load()
    window.addEventListener('keydown', onKeydown)
  })

  onBeforeUnmount(() => {
    window.removeEventListener('keydown', onKeydown)
  })

  return { detail, draft, check, busy, toggle, forward, drop, releaseAll }
}
