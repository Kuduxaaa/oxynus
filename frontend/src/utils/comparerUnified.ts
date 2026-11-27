/**
 * Unified view of a Comparer diff: one column, `-` lines of A before the
 * `+` lines of B in each change block, unchanged lines with a blank
 * gutter, and folded stretches kept as "N unchanged lines" gaps.
 *
 * It is built from the same folded rows as the side-by-side view, so
 * folding, the change cursor and the inline character marks behave the
 * same in both views.
 */

import type { DiffRow } from '@/utils/diff'
import type { DiffDisplay, DiffSide } from '@/utils/comparer'

export type UnifiedSign = ' ' | '-' | '+'

export interface UnifiedLine {
  type:  'line'
  sign:  UnifiedSign
  side:  DiffSide
  row:   DiffRow
  index: number
  first: boolean
}

export interface UnifiedHunk {
  type:  'hunk'
  label: string
}

export interface UnifiedGap {
  type:  'gap'
  start: number
  count: number
}

export type UnifiedItem = UnifiedLine | UnifiedHunk | UnifiedGap

function line(row: DiffRow, index: number, sign: UnifiedSign, seen: Set<number>): UnifiedLine {
  const first = !seen.has(index)

  seen.add(index)

  return { type: 'line', sign, side: sign === '+' ? 'right' : 'left', row, index, first }
}

/**
 * The lines of a change block: every removed or changed line of A, then
 * every added or changed line of B.
 */
function block(rows: { row: DiffRow; index: number }[], seen: Set<number>): UnifiedLine[] {
  const minus = rows.filter((item) => item.row.left !== null).map((item) => line(item.row, item.index, '-', seen))
  const plus = rows.filter((item) => item.row.right !== null).map((item) => line(item.row, item.index, '+', seen))

  return [...minus, ...plus]
}

/**
 * `@@ -a,b +c,d @@` for the lines between two gaps.
 */
export function hunkLabel(lines: UnifiedLine[]): string {
  const left = lines.filter((item) => item.sign !== '+' && item.row.leftNo !== null).map((item) => item.row.leftNo!)
  const right = lines.filter((item) => item.sign !== '-' && item.row.rightNo !== null).map((item) => item.row.rightNo!)
  const range = (numbers: number[]): string => (numbers.length ? `${Math.min(...numbers)},${numbers.length}` : '0,0')

  return `@@ -${range(left)} +${range(right)} @@`
}

/**
 * Unified items from the folded rows of a diff. Hunk headers are added
 * only when something is folded, so a short diff reads as one block.
 */
export function unifiedLines(display: DiffDisplay[]): UnifiedItem[] {
  const seen = new Set<number>()
  const segments: (UnifiedLine[] | UnifiedGap)[] = [[]]

  let pending: { row: DiffRow; index: number }[] = []

  const current = (): UnifiedLine[] => segments[segments.length - 1] as UnifiedLine[]

  const flush = (): void => {
    current().push(...block(pending, seen))
    pending = []
  }

  for (const item of display) {
    if (item.type === 'gap') {
      flush()
      segments.push({ type: 'gap', start: item.start, count: item.count }, [])

      continue
    }

    if (item.row.kind !== 'same') {
      pending.push({ row: item.row, index: item.index })

      continue
    }

    flush()
    current().push(line(item.row, item.index, ' ', seen))
  }

  flush()

  const folded = segments.length > 1

  return segments.flatMap<UnifiedItem>((segment) => {
    if (!Array.isArray(segment)) {
      return [segment]
    }

    if (!segment.length) {
      return []
    }

    return folded ? [{ type: 'hunk', label: hunkLabel(segment) }, ...segment] : segment
  })
}
