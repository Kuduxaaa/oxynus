/**
 * Find in message: matches over the text the viewer shows.
 *
 * The search runs on shown lines only, so while secrets are masked it can
 * find placeholders but never the hidden values. Regular expressions are
 * bounded: the pattern length is capped, patterns with nested quantifiers
 * (the usual catastrophic-backtracking shape) are refused, empty matches
 * are skipped and the number of matches is capped.
 */

import type { TextPiece } from '@/utils/secrets'
import { escapeRegex } from '@/utils/marks'
import type { CodeLine } from './lines'

export const MAX_QUERY = 256
export const MAX_MATCHES = 10_000

export interface FindOptions {
  caseSensitive: boolean
  regex:         boolean
}

export interface FindMatch {
  line:   number
  start:  number
  end:    number
  agent?: boolean
}

export type FindPattern = { pattern: RegExp } | { error: string } | null

const NESTED_QUANTIFIER = /\((?:[^()\\]|\\.)*[+*}]\)\s*[+*{]/

/**
 * Compile the query, or explain why it cannot be used. Null for an empty
 * query.
 */
export function compileFind(query: string, options: FindOptions): FindPattern {
  if (!query) {
    return null
  }

  if (query.length > MAX_QUERY) {
    return { error: `Search is limited to ${MAX_QUERY} characters` }
  }

  const flags = options.caseSensitive ? 'g' : 'gi'

  if (!options.regex) {
    return { pattern: new RegExp(escapeRegex(query), flags) }
  }

  if (NESTED_QUANTIFIER.test(query)) {
    return { error: 'Nested repetition is not allowed in search patterns' }
  }

  try {
    return { pattern: new RegExp(query, flags) }
  } catch (error) {
    return { error: error instanceof Error ? error.message.replace(/^Invalid regular expression: /, '') : 'Invalid pattern' }
  }
}

/**
 * Every match of `pattern` in `lines`, in reading order, capped at
 * MAX_MATCHES.
 */
export function findMatches(lines: CodeLine[], pattern: RegExp): FindMatch[] {
  const matches: FindMatch[] = []

  for (const line of lines) {
    pattern.lastIndex = 0

    for (const match of line.text.matchAll(pattern)) {
      if (!match[0]) {
        continue
      }

      const start = match.index ?? 0

      matches.push({ line: line.index, start, end: start + match[0].length })

      if (matches.length >= MAX_MATCHES) {
        return matches
      }
    }
  }

  return matches
}

/**
 * The pieces of one line with matches wrapped in `tok-find` (and the
 * current match in `tok-find is-current`); an agent's highlight is
 * `tok-agent`. Other classes are kept.
 */
export function highlightLine(pieces: TextPiece[], matches: FindMatch[], current: FindMatch | null): TextPiece[] {
  if (!matches.length) {
    return pieces
  }

  const out: TextPiece[] = []

  let offset = 0

  for (const piece of pieces) {
    const start = offset
    const end = offset + piece.text.length

    let cursor = start

    for (const match of matches) {
      if (match.end <= cursor || match.start >= end) {
        continue
      }

      const from = Math.max(match.start, cursor)
      const to = Math.min(match.end, end)

      if (from > cursor) {
        out.push({ text: piece.text.slice(cursor - start, from - start), cls: piece.cls })
      }

      const isCurrent = current !== null && current.line === match.line && current.start === match.start
      const mark = match.agent ? 'tok-agent' : `tok-find${isCurrent ? ' is-current' : ''}`
      const cls = `${piece.cls} ${mark}`.trim()

      out.push({ text: piece.text.slice(from - start, to - start), cls })
      cursor = to
    }

    if (cursor < end) {
      out.push({ text: piece.text.slice(cursor - start), cls: piece.cls })
    }

    offset = end
  }

  return out
}
