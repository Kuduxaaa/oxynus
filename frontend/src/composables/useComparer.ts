/**
 * State and behaviour of the Comparer pane.
 *
 * The diff options live on the open comparison (and are remembered for
 * the next one); this holds the reveal and fold state, the diff of the
 * two compared flows in every view (split rows, unified lines, byte
 * rows), and the change cursor. `scrollTo` is called after the cursor
 * moves so the view can bring that row into sight.
 */

import { computed, nextTick, ref, watch, type WritableComputedRef } from 'vue'
import type { ComparisonOptions } from '@/api/comparerTypes'
import { useComparerStore } from '@/stores/comparer'
import { diffLines } from '@/utils/diff'
import { byteChangeStarts, differingRows, messageBytes } from '@/utils/comparerBytes'
import { unifiedLines } from '@/utils/comparerUnified'
import { DEFAULT_IGNORED, changeStarts, comparerText, foldRows, headerChoices, toggleHeader, type DiffDisplay, type DiffSide, type HeaderChoice } from '@/utils/comparer'

/**
 * Create the Comparer state for one pane.
 */
export function useComparer(scrollTo: (index: number) => void) {
  const comparer = useComparerStore()

  function option<K extends keyof ComparisonOptions>(key: K): WritableComputedRef<ComparisonOptions[K]> {
    return computed({
      get: () => comparer.options[key],
      set: (value) => comparer.setOption(key, value),
    })
  }

  const part = option('part')
  const view = option('view')
  const bodyOnly = option('body_only')
  const pretty = option('pretty')
  const ignoreWhitespace = option('ignore_whitespace')
  const collapse = option('collapse')
  const ignored = option('ignored_headers')

  const reveal = ref<boolean>(false)
  const openGaps = ref<Set<number>>(new Set())
  const openLines = ref<Set<string>>(new Set())
  const cursor = ref<number>(-1)

  const ignoredSet = computed<Set<string>>(() => new Set(ignored.value.map((name) => name.toLowerCase())))

  const choices = computed<HeaderChoice[]>(() => headerChoices(comparer.left, comparer.right, part.value))

  const hiddenHeaders = computed<number>(() =>
    bodyOnly.value ? 0 : choices.value.filter((choice) => ignoredSet.value.has(choice.name)).length,
  )

  const result = computed(() => {
    const options = { part: part.value, bodyOnly: bodyOnly.value, pretty: pretty.value, ignored: ignoredSet.value }

    return diffLines(comparerText(comparer.left, options), comparerText(comparer.right, options), { ignoreWhitespace: ignoreWhitespace.value })
  })

  const bytes = computed(() => {
    if (view.value !== 'bytes') {
      return null
    }

    const options = { part: part.value, bodyOnly: bodyOnly.value, ignored: ignoredSet.value }
    const a = messageBytes(comparer.left, options)
    const b = messageBytes(comparer.right, options)

    return { a, b, rows: differingRows(a, b) }
  })

  watch([result, view], () => {
    openGaps.value = new Set()
    cursor.value = -1
  })

  const identical = computed<boolean>(() =>
    view.value === 'bytes' ? !bytes.value?.rows.length : !result.value.added && !result.value.removed && !result.value.changed,
  )

  const display = computed<DiffDisplay[]>(() =>
    foldRows(result.value.rows, { collapse: collapse.value, identical: identical.value, openGaps: openGaps.value }),
  )

  const unified = computed(() => (view.value === 'unified' ? unifiedLines(display.value) : []))

  const changes = computed<number[]>(() =>
    view.value === 'bytes' ? byteChangeStarts(bytes.value?.rows ?? []) : changeStarts(result.value.rows),
  )

  function unfold(index: number, side: DiffSide): void {
    openLines.value = new Set(openLines.value).add(`${index}:${side}`)
  }

  function openGap(start: number): void {
    openGaps.value = new Set(openGaps.value).add(start)
  }

  function toggleIgnored(name: string): void {
    ignored.value = toggleHeader(ignored.value, name)
  }

  function resetIgnored(all: boolean): void {
    ignored.value = all ? [...DEFAULT_IGNORED] : []
  }

  /**
   * Move the cursor to the next or previous change, unfolding it when it
   * sits inside a folded gap.
   */
  async function jump(step: number): Promise<void> {
    const list = changes.value

    if (!list.length) {
      return
    }

    const next =
      step > 0
        ? (list.find((index) => index > cursor.value) ?? list[0]!)
        : ([...list].reverse().find((index) => index < cursor.value) ?? list[list.length - 1]!)

    cursor.value = next

    const gap = view.value === 'bytes' ? undefined : display.value.find((item) => item.type === 'gap' && next >= item.start && next < item.start + item.count)

    if (gap?.type === 'gap') {
      openGap(gap.start)
    }

    await nextTick()
    scrollTo(next)
  }

  return {
    comparer,
    part,
    view,
    bodyOnly,
    pretty,
    ignoreWhitespace,
    collapse,
    reveal,
    openLines,
    cursor,
    ignoredSet,
    choices,
    hiddenHeaders,
    result,
    bytes,
    identical,
    display,
    unified,
    changes,
    unfold,
    openGap,
    toggleIgnored,
    resetIgnored,
    jump,
  }
}
