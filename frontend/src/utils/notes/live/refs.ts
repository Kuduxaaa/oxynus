/**
 * Labels for `[[kind:id]]` references, kept in the editor state so the
 * live view can draw chips. The note's resolved links come from the
 * backend; the editor is told about them with `setRefLabels`.
 */

import { StateEffect, StateField } from '@codemirror/state'

export interface RefLabel {
  label:  string
  exists: boolean
}

export type RefLabels = Map<string, RefLabel>

export const setRefLabels = StateEffect.define<RefLabels>()

export const refLabels = StateField.define<RefLabels>({
  create: () => new Map(),
  update(value, transaction) {
    for (const effect of transaction.effects) {
      if (effect.is(setRefLabels)) {
        return effect.value
      }
    }

    return value
  },
})

/**
 * The label to show for a reference: its alias, the resolved label, or
 * `kind id` while the backend has not resolved it yet.
 */
export function refText(labels: RefLabels, kind: string, id: number, alias: string | null): RefLabel {
  const known = labels.get(`${kind}:${id}`)

  return {
    label:  alias ?? known?.label ?? `${kind} ${id}`,
    exists: known?.exists ?? true,
  }
}
