/**
 * Highlight marked strings (a payload, a matched value) inside an already
 * tokenized message.
 *
 * Pure functions, no DOM access, so they are unit tested directly.
 */

import type { Token } from './httpSyntax'

/**
 * Escape a literal string for use inside a regular expression.
 */
export function escapeRegex(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/**
 * Split tokens around every occurrence of the marked strings and add the
 * `tok-mark` class to the matched parts. Matches that span two tokens are
 * marked per token part. Empty needles are ignored.
 */
export function applyMarks(list: Token[], marks: string[]): Token[] {
  const needles = marks.filter(Boolean)

  if (!needles.length) {
    return list
  }

  const pattern = new RegExp(`(${needles.map(escapeRegex).join('|')})`, 'g')
  const out: Token[] = []

  for (const token of list) {
    let last = 0

    for (const match of token.text.matchAll(pattern)) {
      const index = match.index ?? 0

      if (index > last) {
        out.push({ text: token.text.slice(last, index), cls: token.cls })
      }

      out.push({ text: match[0], cls: `${token.cls} tok-mark` })
      last = index + match[0].length
    }

    if (last < token.text.length) {
      out.push({ text: token.text.slice(last), cls: token.cls })
    }
  }

  return out
}
