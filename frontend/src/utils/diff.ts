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

type Op = { kind: 'same' | 'removed' | 'added'; line: string; other?: string }

function lcsOps(a: string[], b: string[], key: (line: string) => string): Op[] {
  const ka = a.map(key)
  const kb = b.map(key)
  const n = a.length
  const m = b.length
  const table = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1))

  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      table[i]![j] = ka[i] === kb[j] ? table[i + 1]![j + 1]! + 1 : Math.max(table[i + 1]![j]!, table[i]![j + 1]!)
    }
  }

  const ops: Op[] = []

  let i = 0
  let j = 0

  while (i < n && j < m) {
    if (ka[i] === kb[j]) {
      ops.push({ kind: 'same', line: a[i]!, other: b[j]! })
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

export interface DiffOptions {
  ignoreWhitespace?: boolean
}

/**
 * Compare two texts line by line. With `ignoreWhitespace`, lines that
 * differ only in spacing count as equal; the original text is kept for
 * display.
 */
export function diffLines(left: string, right: string, options: DiffOptions = {}): DiffResult {
  const a = left.replace(/\r\n/g, '\n').split('\n')
  const b = right.replace(/\r\n/g, '\n').split('\n')
  const truncated = a.length > LINE_LIMIT || b.length > LINE_LIMIT
  const key = (line: string): string => (options.ignoreWhitespace ? line.replace(/\s+/g, ' ').trim() : line)
  const ops = lcsOps(a.slice(0, LINE_LIMIT), b.slice(0, LINE_LIMIT), key)
  const rows: DiffRow[] = []

  let leftNo = 0
  let rightNo = 0
  let index = 0

  while (index < ops.length) {
    const op = ops[index]!

    if (op.kind === 'same') {
      rows.push({ kind: 'same', left: op.line, right: op.other ?? op.line, leftNo: ++leftNo, rightNo: ++rightNo })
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

export interface InlinePart {
  text:    string
  changed: boolean
}

const TOKEN = /\s+|[A-Za-z0-9_]+|[^\sA-Za-z0-9_]/g
const INLINE_BUDGET = 60_000

function merge(parts: InlinePart[]): InlinePart[] {
  return parts.reduce<InlinePart[]>((list, part) => {
    const last = list[list.length - 1]

    if (last && last.changed === part.changed) {
      last.text += part.text
    } else if (part.text) {
      list.push({ ...part })
    }

    return list
  }, [])
}

/**
 * Mark what changed inside a pair of lines.
 *
 * Words and punctuation are compared with an LCS; when the pair is too
 * long for that budget, only the common prefix and suffix are kept as
 * unchanged and the middle is marked.
 */
export function inlineDiff(left: string, right: string): { left: InlinePart[]; right: InlinePart[] } {
  const a = left.match(TOKEN) ?? []
  const b = right.match(TOKEN) ?? []

  if (a.length * b.length > INLINE_BUDGET) {
    let start = 0

    while (start < left.length && start < right.length && left[start] === right[start]) start += 1

    let end = 0

    while (end < left.length - start && end < right.length - start && left[left.length - 1 - end] === right[right.length - 1 - end]) end += 1

    const side = (text: string): InlinePart[] =>
      merge([
        { text: text.slice(0, start), changed: false },
        { text: text.slice(start, text.length - end), changed: true },
        { text: text.slice(text.length - end), changed: false },
      ])

    return { left: side(left), right: side(right) }
  }

  const n = a.length
  const m = b.length
  const table = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1))

  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      table[i]![j] = a[i] === b[j] ? table[i + 1]![j + 1]! + 1 : Math.max(table[i + 1]![j]!, table[i]![j + 1]!)
    }
  }

  const outLeft: InlinePart[] = []
  const outRight: InlinePart[] = []

  let i = 0
  let j = 0

  while (i < n && j < m) {
    if (a[i] === b[j]) {
      outLeft.push({ text: a[i]!, changed: false })
      outRight.push({ text: b[j]!, changed: false })
      i += 1
      j += 1
    } else if (table[i + 1]![j]! >= table[i]![j + 1]!) {
      outLeft.push({ text: a[i++]!, changed: true })
    } else {
      outRight.push({ text: b[j++]!, changed: true })
    }
  }

  while (i < n) outLeft.push({ text: a[i++]!, changed: true })
  while (j < m) outRight.push({ text: b[j++]!, changed: true })

  return { left: merge(outLeft), right: merge(outRight) }
}
