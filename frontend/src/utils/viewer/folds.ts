/**
 * Foldable blocks of pretty JSON and markup, by line.
 *
 * Pretty output puts one opening bracket or tag at the end or start of a
 * line, so blocks are found line by line: JSON by bracket depth outside
 * strings, markup by matching an opening tag with its closing tag. Only
 * blocks that span more than one line can fold. Pure, unit tested.
 */

import type { BodyLanguage } from '@/utils/syntaxTokens'

export type FoldMap = Map<number, number>

const VOID_TAGS = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'])

/**
 * Bracket balance of one JSON line, ignoring brackets inside strings.
 */
function jsonDelta(text: string): { opens: number; closes: number; trailingOpen: boolean } {
  let opens = 0
  let closes = 0
  let inString = false
  let escaped = false
  let lastSignificant = ''

  for (const char of text) {
    if (inString) {
      if (escaped) {
        escaped = false
      } else if (char === '\\') {
        escaped = true
      } else if (char === '"') {
        inString = false
      }

      continue
    }

    if (char === '"') {
      inString = true
    } else if (char === '{' || char === '[') {
      opens += 1
    } else if (char === '}' || char === ']') {
      closes += 1
    }

    if (char.trim()) {
      lastSignificant = char
    }
  }

  return { opens, closes, trailingOpen: lastSignificant === '{' || lastSignificant === '[' }
}

function jsonFolds(lines: string[]): FoldMap {
  const folds: FoldMap = new Map()
  const stack: number[] = []

  lines.forEach((text, index) => {
    const { opens, closes, trailingOpen } = jsonDelta(text)

    for (let count = 0; count < closes - (trailingOpen ? 0 : opens); count += 1) {
      const start = stack.pop()

      if (start !== undefined && index > start) {
        folds.set(start, index)
      }
    }

    if (trailingOpen && opens > closes) {
      stack.push(index)
    }
  })

  return folds
}

function markupFolds(lines: string[]): FoldMap {
  const folds: FoldMap = new Map()
  const stack: { name: string; line: number }[] = []

  lines.forEach((text, index) => {
    const line = text.trim()
    const closing = /^<\/([\w:.-]+)\s*>$/.exec(line)

    if (closing) {
      const name = closing[1]!.toLowerCase()
      const at = stack.map((entry) => entry.name).lastIndexOf(name)

      if (at >= 0) {
        const open = stack[at]!

        stack.length = at

        if (index > open.line) {
          folds.set(open.line, index)
        }
      }

      return
    }

    const opening = /^<([\w:.-]+)(?:\s[^>]*)?>$/.exec(line)

    if (opening && !line.endsWith('/>')) {
      const name = opening[1]!.toLowerCase()

      if (!VOID_TAGS.has(name)) {
        stack.push({ name, line: index })
      }
    }
  })

  return folds
}

/**
 * Fold ranges as start line → end line (inclusive) for a language.
 */
export function foldRanges(lines: string[], language: BodyLanguage): FoldMap {
  if (language === 'json') {
    return jsonFolds(lines)
  }

  if (language === 'markup') {
    return markupFolds(lines)
  }

  return new Map()
}

/**
 * Line indices still visible with `folded` blocks collapsed. A folded
 * block keeps its first line; nested folds inside it are hidden with it.
 */
export function visibleLines(count: number, folds: FoldMap, folded: Set<number>): number[] {
  const visible: number[] = []

  let index = 0

  while (index < count) {
    visible.push(index)

    const end = folded.has(index) ? folds.get(index) : undefined

    index = end !== undefined ? end + 1 : index + 1
  }

  return visible
}

/**
 * The folded block (by start line) that hides `line`, so find can unfold
 * it to show a match. Null when the line is visible.
 */
export function foldHiding(line: number, folds: FoldMap, folded: Set<number>): number | null {
  for (const start of folded) {
    const end = folds.get(start)

    if (end !== undefined && line > start && line <= end) {
      return start
    }
  }

  return null
}
