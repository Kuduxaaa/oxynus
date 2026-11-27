/**
 * Line diff for comparing two HTTP messages.
 *
 * A longest-common-subsequence diff over lines, paired into side-by-side
 * rows so a changed line shows the old text on the left and the new text
 * on the right. Inputs beyond the line limit are compared only up to the
 * limit and reported as truncated, keeping the work bounded.
 */

export type DiffKind = 'same' | 'removed' | 'added' | 'changed'

export interface DiffRow {
  kind:  DiffKind
  left:  string | null
  right: string | null
  leftNo:  number | null
  rightNo: number | null
}

export interface DiffResult {
  rows:      DiffRow[]
  added:     number
  removed:   number
  changed:   number
  truncated: boolean
}

const LINE_LIMIT = 4000

type Op = { kind: 'same' | 'removed' | 'added'; line: string }

function lcsOps(a: string[], b: string[]): Op[] {
  const n = a.length
  const m = b.length
  const table = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1))

  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      table[i]![j] = a[i] === b[j] ? table[i + 1]![j + 1]! + 1 : Math.max(table[i + 1]![j]!, table[i]![j + 1]!)
    }
  }

  const ops: Op[] = []

  let i = 0
  let j = 0

  while (i < n && j < m) {
    if (a[i] === b[j]) {
      ops.push({ kind: 'same', line: a[i]! })
      i += 1
      j += 1
    } else if (table[i + 1]![j]! >= table[i]![j + 1]!) {
      ops.push({ kind: 'removed', line: a[i]! })
      i += 1
    } else {
      ops.push({ kind: 'added', line: b[j]! })
      j += 1
    }
  }

  while (i < n) ops.push({ kind: 'removed', line: a[i++]! })
  while (j < m) ops.push({ kind: 'added', line: b[j++]! })

  return ops
}

/**
 * Compare two texts line by line.
 */
export function diffLines(left: string, right: string): DiffResult {
  const a = left.replace(/\r\n/g, '\n').split('\n')
  const b = right.replace(/\r\n/g, '\n').split('\n')
  const truncated = a.length > LINE_LIMIT || b.length > LINE_LIMIT
  const ops = lcsOps(a.slice(0, LINE_LIMIT), b.slice(0, LINE_LIMIT))
  const rows: DiffRow[] = []

  let leftNo = 0
  let rightNo = 0
  let index = 0

  while (index < ops.length) {
    const op = ops[index]!

    if (op.kind === 'same') {
      rows.push({ kind: 'same', left: op.line, right: op.line, leftNo: ++leftNo, rightNo: ++rightNo })
      index += 1

      continue
    }

    const removed: string[] = []
    const added: string[] = []

    while (index < ops.length && ops[index]!.kind !== 'same') {
      const current = ops[index]!

      if (current.kind === 'removed') removed.push(current.line)
      else added.push(current.line)

      index += 1
    }

    const span = Math.max(removed.length, added.length)

    for (let k = 0; k < span; k++) {
      const l = removed[k] ?? null
      const r = added[k] ?? null
      const kind: DiffKind = l !== null && r !== null ? 'changed' : l !== null ? 'removed' : 'added'

      rows.push({
        kind,
        left:    l,
        right:   r,
        leftNo:  l !== null ? ++leftNo : null,
        rightNo: r !== null ? ++rightNo : null,
      })
    }
  }

  return {
    rows,
    added:   rows.filter((row) => row.kind === 'added').length,
    removed: rows.filter((row) => row.kind === 'removed').length,
    changed: rows.filter((row) => row.kind === 'changed').length,
    truncated,
  }
}
