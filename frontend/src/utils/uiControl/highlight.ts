/**
 * Where an agent's highlight falls (`docs/agents/ui-control.md`,
 * "Highlights"): the nth occurrence of a text (case-insensitive) or a
 * range of lines (1-based, inclusive), in a document or in the lines a
 * viewer shows. Matching runs on what is shown, so a masked value only
 * ever matches its mask. Pure, so the ranges are tested.
 */

import type { UiHighlightSpec } from '@/api/uiControlTypes'
import type { FindMatch } from '@/utils/viewer/find'

export interface TextRange {
  from: number
  to:   number
}

interface ShownLine {
  index: number
  text:  string
}

/**
 * The nth occurrence (1-based) of a text in a document.
 */
export function textRange(doc: string, text: string, occurrence = 1): TextRange | null {
  if (!text) {
    return null
  }

  const haystack = doc.toLowerCase()
  const needle = text.toLowerCase()

  let from = -1

  for (let seen = 0; seen < Math.max(1, occurrence); seen += 1) {
    from = haystack.indexOf(needle, from + 1)

    if (from < 0) {
      return null
    }
  }

  return { from, to: from + needle.length }
}

/**
 * A range of whole lines (1-based, inclusive; the end is clamped to the
 * last line), or null when the first line is past the end.
 */
export function lineRange(doc: string, start: number, end = start): TextRange | null {
  const lines = doc.split('\n')

  if (start < 1 || start > lines.length) {
    return null
  }

  const last = Math.min(Math.max(end, start), lines.length)
  const from = lines.slice(0, start - 1).reduce((sum, line) => sum + line.length + 1, 0)
  const to = lines.slice(0, last).reduce((sum, line) => sum + line.length + 1, 0) - 1

  return { from, to: Math.max(from, to) }
}

/**
 * The range a highlight covers in a document.
 */
export function documentRange(doc: string, spec: UiHighlightSpec): TextRange | null {
  if (spec.text) {
    return textRange(doc, spec.text, spec.occurrence ?? 1)
  }

  return spec.line_start ? lineRange(doc, spec.line_start, spec.line_end ?? spec.line_start) : null
}

/**
 * The matches a highlight covers in the lines a viewer shows: the nth
 * occurrence of a text on one line, or every line of a range.
 */
export function shownMatches(lines: ShownLine[], spec: UiHighlightSpec): FindMatch[] {
  if (spec.text) {
    const needle = spec.text.toLowerCase()

    let seen = 0

    for (const line of lines) {
      const haystack = line.text.toLowerCase()

      for (let at = haystack.indexOf(needle); at >= 0; at = haystack.indexOf(needle, at + 1)) {
        seen += 1

        if (seen === (spec.occurrence ?? 1)) {
          return [{ line: line.index, start: at, end: at + needle.length, agent: true }]
        }
      }
    }

    return []
  }

  const first = (spec.line_start ?? 0) - 1
  const last = (spec.line_end ?? spec.line_start ?? 0) - 1

  return lines
    .filter((line) => line.index >= first && line.index <= last && line.text.length > 0)
    .map((line) => ({ line: line.index, start: 0, end: line.text.length, agent: true }))
}

/**
 * The text of Markdown lines as the reading view shows it: list, quote,
 * heading and task markers and emphasis marks removed.
 */
export function readableLine(line: string): string {
  return line
    .replace(/^\s*(?:#{1,6}\s+|>\s?|[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)/, '')
    .replace(/\[\[[a-z_]+:[^\]|]+\|([^\]]+)\]\]/g, '$1')
    .replace(/[*_`~]/g, '')
    .trim()
}

/**
 * What to look for in a rendered document: the text itself, or the
 * readable first and last lines of a range.
 */
export function readableTargets(doc: string, spec: UiHighlightSpec): { start: string; end: string; occurrence: number } | null {
  if (spec.text) {
    return { start: spec.text, end: spec.text, occurrence: spec.occurrence ?? 1 }
  }

  if (!spec.line_start) {
    return null
  }

  const lines = doc.split('\n').slice(spec.line_start - 1, spec.line_end ?? spec.line_start).map(readableLine).filter(Boolean)

  return lines.length ? { start: lines[0]!, end: lines[lines.length - 1]!, occurrence: 1 } : null
}
