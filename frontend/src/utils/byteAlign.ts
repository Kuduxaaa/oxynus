/**
 * Alignment of two byte strings for the Comparer's bytes view.
 *
 * The bytes both sides share at the start and the end are set aside, then
 * the middle is diffed with Myers' algorithm, so an inserted byte shifts
 * nothing after it. A run of removed bytes next to a run of added ones is
 * shown as changed bytes side by side. Myers' cost grows with the size
 * of the middle times the number of edits, so the edit budget is
 * MAX_EDITS, lowered for large middles to keep the work near WORK_LIMIT
 * byte comparisons. When the middle needs more edits than that, the
 * sides are compared position by position instead (`aligned: false`);
 * the view says so.
 *
 * The result is two index lists of equal length: slot `i` shows byte
 * `left[i]` of A and byte `right[i]` of B, where -1 is a gap.
 */

export const MAX_EDITS = 2000

export const WORK_LIMIT = 40_000_000

export interface ByteAlignment {
  left:    Int32Array
  right:   Int32Array
  aligned: boolean
}

type Edit = 0 | 1 | 2

const KEEP: Edit = 0
const DELETE: Edit = 1
const INSERT: Edit = 2

/**
 * The edit script turning `a[aStart..aEnd)` into `b[bStart..bEnd)`, or
 * null when it needs more than `limit` edits.
 */
function myers(a: Uint8Array, b: Uint8Array, aStart: number, aEnd: number, bStart: number, bEnd: number, limit: number): Edit[] | null {
  const n = aEnd - aStart
  const m = bEnd - bStart
  const max = Math.min(n + m, limit)
  const trace: Int32Array[] = []
  let v = new Int32Array(3)
  let found = -1

  for (let d = 0; d <= max; d++) {
    const next = new Int32Array(2 * d + 3)
    const at = (k: number, of: Int32Array, depth: number): number => of[k + depth] ?? 0

    for (let k = -d; k <= d; k += 2) {
      const down = k === -d || (k !== d && at(k - 1, v, d) < at(k + 1, v, d))
      let x = down ? at(k + 1, v, d) : at(k - 1, v, d) + 1
      let y = x - k

      while (x < n && y < m && a[aStart + x] === b[bStart + y]) {
        x++
        y++
      }

      next[k + d + 1] = x

      if (x >= n && y >= m) {
        found = d
      }
    }

    trace.push(next)
    v = next

    if (found >= 0) {
      break
    }
  }

  if (found < 0) {
    return null
  }

  const edits: Edit[] = []
  let x = n
  let y = m

  for (let d = found; d > 0; d--) {
    const previous = trace[d - 1]!
    const k = x - y
    const at = (index: number): number => previous[index + d] ?? 0
    const down = k === -d || (k !== d && at(k - 1) < at(k + 1))
    const prevK = down ? k + 1 : k - 1
    const prevX = at(prevK)
    const prevY = prevX - prevK

    while (x > prevX && y > prevY) {
      edits.push(KEEP)
      x--
      y--
    }

    edits.push(down ? INSERT : DELETE)
    x = prevX
    y = prevY
  }

  while (x > 0 && y > 0) {
    edits.push(KEEP)
    x--
    y--
  }

  return edits.reverse()
}

/**
 * Slots for an edit script, pairing removed and added runs as changes.
 */
function slots(edits: Edit[], aStart: number, bStart: number, left: number[], right: number[]): void {
  let x = aStart
  let y = bStart
  let index = 0

  while (index < edits.length) {
    if (edits[index] === KEEP) {
      left.push(x++)
      right.push(y++)
      index++

      continue
    }

    let removed = 0
    let added = 0

    while (index < edits.length && edits[index] !== KEEP) {
      if (edits[index] === DELETE) {
        removed++
      } else {
        added++
      }

      index++
    }

    for (let slot = 0; slot < Math.max(removed, added); slot++) {
      left.push(slot < removed ? x++ : -1)
      right.push(slot < added ? y++ : -1)
    }
  }
}

/**
 * Align two byte strings.
 */
export function alignBytes(a: Uint8Array, b: Uint8Array, limit = MAX_EDITS): ByteAlignment {
  let prefix = 0

  while (prefix < a.length && prefix < b.length && a[prefix] === b[prefix]) {
    prefix++
  }

  let suffix = 0

  while (suffix < a.length - prefix && suffix < b.length - prefix && a[a.length - 1 - suffix] === b[b.length - 1 - suffix]) {
    suffix++
  }

  const middle = a.length + b.length - 2 * (prefix + suffix)
  const budget = Math.min(limit, Math.max(16, Math.floor(WORK_LIMIT / Math.max(1, middle))))
  const edits = myers(a, b, prefix, a.length - suffix, prefix, b.length - suffix, budget)

  if (edits === null) {
    const length = Math.max(a.length, b.length)
    const left = new Int32Array(length)
    const right = new Int32Array(length)

    for (let index = 0; index < length; index++) {
      left[index] = index < a.length ? index : -1
      right[index] = index < b.length ? index : -1
    }

    return { left, right, aligned: false }
  }

  const left: number[] = []
  const right: number[] = []

  for (let index = 0; index < prefix; index++) {
    left.push(index)
    right.push(index)
  }

  slots(edits, prefix, prefix, left, right)

  for (let index = 0; index < suffix; index++) {
    left.push(a.length - suffix + index)
    right.push(b.length - suffix + index)
  }

  return { left: Int32Array.from(left), right: Int32Array.from(right), aligned: true }
}
