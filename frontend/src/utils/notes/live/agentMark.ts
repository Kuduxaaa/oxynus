/**
 * An agent's highlight in the note editor (`docs/agents/ui-control.md`):
 * a temporary decoration, never part of the document or its history,
 * drawn in soft vermillion with a gentle fade and scrolled into view. It
 * follows edits, and Esc or a click in the editor removes it.
 */

import { StateEffect, StateField, type Extension } from '@codemirror/state'
import { Decoration, EditorView, keymap, type DecorationSet } from '@codemirror/view'

export interface MarkRange {
  from: number
  to:   number
}

export const setAgentMark = StateEffect.define<MarkRange | null>()

const markDecoration = Decoration.mark({ class: 'cm-pn-agent', attributes: { 'data-agent-mark': 'true' } })

const agentMarkField = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(value, transaction) {
    for (const effect of transaction.effects) {
      if (effect.is(setAgentMark)) {
        return effect.value && effect.value.to > effect.value.from ? Decoration.set([markDecoration.range(effect.value.from, effect.value.to)]) : Decoration.none
      }
    }

    return transaction.docChanged ? value.map(transaction.changes) : value
  },
  provide: (field) => EditorView.decorations.from(field),
})

/**
 * Whether the editor shows an agent highlight.
 */
export function hasAgentMark(view: EditorView): boolean {
  return view.state.field(agentMarkField, false)?.size ? true : false
}

/**
 * Remove the highlight; true when there was one.
 */
export function clearAgentMark(view: EditorView): boolean {
  if (!hasAgentMark(view)) {
    return false
  }

  view.dispatch({ effects: setAgentMark.of(null) })

  return true
}

/**
 * Highlight a range and bring it into view (clamped to the document).
 */
export function showAgentMark(view: EditorView, range: MarkRange): void {
  const length = view.state.doc.length
  const from = Math.max(0, Math.min(range.from, length))
  const to = Math.max(from, Math.min(range.to, length))

  view.dispatch({ effects: [setAgentMark.of({ from, to }), EditorView.scrollIntoView(from, { y: 'center' })] })
}

export const agentMark: Extension = [
  agentMarkField,
  keymap.of([{ key: 'Escape', run: clearAgentMark }]),
  EditorView.domEventHandlers({
    mousedown: (_event, view) => {
      clearAgentMark(view)

      return false
    },
  }),
]
