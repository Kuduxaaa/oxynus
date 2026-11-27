/**
 * State and behaviour of the Comparer pane.
 *
 * Holds the remembered diff options, the reveal and fold state, the diff
 * of the two compared flows, the rows to render and the change cursor.
 * `scrollToRow` is called after the cursor moves so the view can bring
 * that row into sight.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, nextTick, ref, watch } from 'vue'
import { useComparerStore } from '@/stores/comparer'
import { diffLines } from '@/utils/diff'
import {
  DEFAULT_IGNORED,
  changeStarts,
  comparerText,
  foldRows,
  headerChoices,
  toggleHeader,
  type ComparerPart,
  type DiffDisplay,
  type DiffSide,
  type HeaderChoice,
} from '@/utils/comparer'

/**
 * Create the Comparer state for one pane.
 */
export function useComparer(scrollToRow: (index: number) => void) {
  const comparer = useComparerStore()

  const part = useLocalStorage<ComparerPart>('phantom.comparer.part', 'response')
  const bodyOnly = useLocalStorage<boolean>('phantom.comparer.bodyOnly', false)
  const pretty = useLocalStorage<boolean>('phantom.comparer.pretty', true)
  const ignoreWhitespace = useLocalStorage<boolean>('phantom.comparer.ignoreWhitespace', false)
  const collapse = useLocalStorage<boolean>('phantom.comparer.collapse', true)
  const ignored = useLocalStorage<string[]>('phantom.comparer.ignoredHeaders', DEFAULT_IGNORED)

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

  watch(result, () => {
    openGaps.value = new Set()
    cursor.value = -1
  })

  const identical = computed<boolean>(() => !result.value.added && !result.value.removed && !result.value.changed)

  const display = computed<DiffDisplay[]>(() =>
    foldRows(result.value.rows, { collapse: collapse.value, identical: identical.value, openGaps: openGaps.value }),
  )

  const changes = computed<number[]>(() => changeStarts(result.value.rows))

  function unfold(index: number, side: DiffSide): void {
    openLines.value = new Set(openLines.value).add(`${index}:${side}`)
  }

  function openGap(start: number): void {
    openGaps.value = new Set(openGaps.value).add(start)
  }

  function toggleIgnored(name: string): void {
    ignored.value = toggleHeader(ignored.value, name)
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

    const gap = display.value.find((item) => item.type === 'gap' && next >= item.start && next < item.start + item.count)

    if (gap?.type === 'gap') {
      openGap(gap.start)
    }

    await nextTick()
    scrollToRow(next)
  }

  return {
    comparer,
    part,
    bodyOnly,
    pretty,
    ignoreWhitespace,
    collapse,
    ignored,
    reveal,
    openLines,
    cursor,
    ignoredSet,
    choices,
    hiddenHeaders,
    result,
    identical,
    display,
    changes,
    unfold,
    openGap,
    toggleIgnored,
    jump,
  }
}
