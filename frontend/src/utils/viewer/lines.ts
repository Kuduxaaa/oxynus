/**
 * Split highlighted pieces into lines for the code view.
 *
 * Each line keeps its own pieces (a piece that spans a line break is cut
 * in two with the same class), so the view can number, fold, virtualize
 * and search line by line. Pure, so it is unit tested directly.
 */

import type { TextPiece } from '@/utils/secrets'

export interface CodeLine {
  index:  number
  pieces: TextPiece[]
  text:   string
}

/**
 * Lines of `pieces`. A trailing line break does not create an empty last
 * line; an empty input gives no lines.
 */
export function splitLines(pieces: TextPiece[]): CodeLine[] {
  const lines: CodeLine[] = []

  let current: TextPiece[] = []
  let text = ''

  function close(): void {
    lines.push({ index: lines.length, pieces: current, text })
    current = []
    text = ''
  }

  for (const piece of pieces) {
    const parts = piece.text.split('\n')

    parts.forEach((part, position) => {
      if (position > 0) {
        close()
      }

      if (part) {
        current.push({ text: part, cls: piece.cls })
        text += part
      }
    })
  }

  if (current.length || text) {
    close()
  }

  return lines
}

/**
 * Plain text lines (for the hex dump and other unhighlighted text).
 */
export function textLines(text: string): CodeLine[] {
  return splitLines(text ? [{ text, cls: '' }] : [])
}

/**
 * Width of the line-number gutter in characters for `count` lines.
 */
export function gutterWidth(count: number): number {
  return Math.max(2, String(Math.max(count, 1)).length)
}
