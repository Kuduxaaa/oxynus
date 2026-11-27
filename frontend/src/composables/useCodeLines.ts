/**
 * Lines of a code view with folding: the shown pieces split into lines,
 * the foldable blocks of pretty JSON or markup, the folded set (per view,
 * reset when the content changes) and the lines still visible.
 */

import { computed, ref, watch, type Ref } from 'vue'
import type { TextPiece } from '@/utils/secrets'
import type { BodyLanguage } from '@/utils/syntaxTokens'
import { foldHiding, foldRanges, visibleLines, type FoldMap } from '@/utils/viewer/folds'
import { splitLines, textLines, type CodeLine } from '@/utils/viewer/lines'

export function useCodeLines(pieces: Ref<TextPiece[] | null>, text: Ref<string>, foldLanguage: Ref<BodyLanguage | null>) {
  const folded = ref<Set<number>>(new Set())

  const lines = computed<CodeLine[]>(() => (pieces.value ? splitLines(pieces.value) : textLines(text.value)))

  const folds = computed<FoldMap>(() =>
    foldLanguage.value ? foldRanges(lines.value.map((line) => line.text), foldLanguage.value) : new Map(),
  )

  const visible = computed<number[]>(() => visibleLines(lines.value.length, folds.value, folded.value))

  watch(folds, () => {
    folded.value = new Set()
  })

  function toggle(line: number): void {
    const next = new Set(folded.value)

    if (next.has(line)) {
      next.delete(line)
    } else if (folds.value.has(line)) {
      next.add(line)
    }

    folded.value = next
  }

  /**
   * Fold every block below the outermost one, so the top-level structure
   * stays readable.
   */
  function foldAll(): void {
    const starts = [...folds.value.keys()].sort((a, b) => a - b)
    const outer = starts[0]

    folded.value = new Set(starts.filter((start) => start !== outer || starts.length === 1))
  }

  function unfoldAll(): void {
    folded.value = new Set()
  }

  /**
   * Unfold whatever hides `line`, so a find match can be shown.
   */
  function reveal(line: number): void {
    let hiding = foldHiding(line, folds.value, folded.value)

    if (hiding === null) {
      return
    }

    const next = new Set(folded.value)

    while (hiding !== null) {
      next.delete(hiding)
      hiding = foldHiding(line, folds.value, next)
    }

    folded.value = next
  }

  return { lines, folds, folded, visible, toggle, foldAll, unfoldAll, reveal }
}

export type CodeLinesState = ReturnType<typeof useCodeLines>
