/**
 * An agent's highlight in a rendered reading view (a note in Read mode,
 * a final report section): a CSS custom highlight over the text the
 * page shows, so nothing is added to the rendered document and a masked
 * credential only ever matches its mask. One highlight at a time.
 */

const NAME = 'phantom-agent'

export interface ReadTargets {
  start:      string
  end:        string
  occurrence: number
}

/**
 * Where the targets fall in the shown text: from the nth occurrence of
 * `start` to the end of the first `end` after it (case-insensitive).
 */
export function spanOf(text: string, targets: ReadTargets): { from: number; to: number } | null {
  const haystack = text.toLowerCase()
  const start = targets.start.toLowerCase()

  let from = -1

  for (let seen = 0; seen < Math.max(1, targets.occurrence); seen += 1) {
    from = haystack.indexOf(start, from + 1)

    if (from < 0) {
      return null
    }
  }

  if (targets.end === targets.start) {
    return { from, to: from + start.length }
  }

  const end = haystack.indexOf(targets.end.toLowerCase(), from)

  return end < 0 ? { from, to: from + start.length } : { from, to: end + targets.end.length }
}

function registry(): { set: (name: string, value: unknown) => void; delete: (name: string) => void } | null {
  const css = (globalThis as { CSS?: { highlights?: { set: (name: string, value: unknown) => void; delete: (name: string) => void } } }).CSS

  return css?.highlights ?? null
}

/**
 * Highlight the targets inside a root element and scroll them into view.
 *
 * Returns:
 *   Whether they were found.
 */
export function showReadMark(root: HTMLElement, targets: ReadTargets): boolean {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const nodes: Text[] = []

  let text = ''

  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    nodes.push(node as Text)
    text += node.textContent ?? ''
  }

  const span = spanOf(text, targets)

  if (!span) {
    clearReadMark()

    return false
  }

  const range = document.createRange()

  let offset = 0

  for (const node of nodes) {
    const length = node.textContent?.length ?? 0

    if (span.from >= offset && span.from <= offset + length) {
      range.setStart(node, span.from - offset)
    }

    if (span.to >= offset && span.to <= offset + length) {
      range.setEnd(node, span.to - offset)

      break
    }

    offset += length
  }

  const Highlight = (globalThis as { Highlight?: new (range: Range) => unknown }).Highlight

  if (Highlight) {
    registry()?.set(NAME, new Highlight(range))
  }

  range.startContainer.parentElement?.scrollIntoView({ block: 'center' })

  return true
}

/**
 * Remove the highlight.
 */
export function clearReadMark(): void {
  registry()?.delete(NAME)
}
