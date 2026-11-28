/**
 * Apply an agent's highlight in the view that shows its object
 * (`docs/agents/ui-control.md`, "Highlights"), then report whether it
 * was found:
 *
 * - `useEditorAgentMark`: the live note editor (notes and report
 *   sections), as a temporary CodeMirror decoration;
 * - `useReadAgentMark`: a rendered reading view, as a CSS custom
 *   highlight over what is shown (so a masked value only matches its
 *   mask), cleared by Esc or a click;
 * - `useMarkRequest`: the plumbing, also used by the message viewer.
 *
 * A request applies once per highlight, when the view mounts or when a
 * new one arrives for the object it shows.
 */

import { nextTick, onScopeDispose, watch, type Ref, type ShallowRef } from 'vue'
import { useEventListener } from '@vueuse/core'
import type { EditorView } from '@codemirror/view'
import { useUiControlStore, type AgentMark } from '@/stores/uiControl'
import { clearAgentMark, showAgentMark } from '@/utils/notes/live/agentMark'
import { documentRange, readableTargets } from '@/utils/uiControl/highlight'
import { clearReadMark, showReadMark } from '@/utils/uiControl/readMark'

type Key = () => string | null

/**
 * Apply each new highlight for the object a view shows, once it is
 * ready, and report the result.
 */
export function useMarkRequest(key: Key, ready: () => boolean, apply: (mark: AgentMark) => boolean | Promise<boolean>): void {
  const control = useUiControlStore()

  let applied = 0

  watch(
    () => [control.mark, key(), ready()] as const,
    ([mark, current, isReady]) => {
      if (!mark || !isReady || mark.key !== current || mark.tick === applied) {
        return
      }

      applied = mark.tick
      void nextTick(async () => control.applied(mark.tick, await apply(mark)))
    },
    { immediate: true },
  )
}

/**
 * Highlight in a live editor.
 */
export function useEditorAgentMark(view: ShallowRef<EditorView | null>, key: Key): void {
  useMarkRequest(key, () => view.value !== null, (mark) => {
    const editor = view.value!
    const range = documentRange(editor.state.doc.toString(), mark)

    if (range) {
      showAgentMark(editor, range)
    } else {
      clearAgentMark(editor)
    }

    return range !== null
  })
}

/**
 * Highlight in a rendered reading view of a Markdown document.
 */
export function useReadAgentMark(root: Ref<HTMLElement | null>, key: Key, doc: () => string): void {
  useMarkRequest(key, () => root.value !== null, (mark) => {
    const targets = readableTargets(doc(), mark)

    return Boolean(root.value && targets && showReadMark(root.value, targets))
  })

  useEventListener(window, 'keydown', (event: KeyboardEvent) => event.key === 'Escape' && clearReadMark())
  useEventListener(window, 'pointerdown', () => clearReadMark())

  onScopeDispose(clearReadMark)
}
