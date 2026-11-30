/**
 * Block-level Markdown into a node tree for the note preview: headings,
 * paragraphs (line breaks kept), lists with task items (carrying their
 * source line so a click can toggle them), fenced code, quotes, rules and
 * tables (a header row, a `|---|:---:|` delimiter row, then body rows).
 * An ordered list keeps the number it starts at, items separated by blank
 * lines stay one list, and indented lines under an item continue it.
 * Like the inline parser it never produces HTML.
 */

import { parseInline, type Inline } from './inline'
import { taskState } from './tasks'

export interface ListItem {
  inline: Inline[]
  task:   boolean | null
  line:   number
}

export type Block =
  | { type: 'heading';   level: number; inline: Inline[] }
  | { type: 'paragraph'; inline: Inline[] }
  | { type: 'list';      ordered: boolean; start: number; items: ListItem[] }
  | { type: 'code';      lang: string; text: string }
  | { type: 'quote';     blocks: Block[] }
  | { type: 'rule' }
  | { type: 'table';     align: Align[]; head: Inline[][]; rows: Inline[][][] }

export type Align = 'left' | 'center' | 'right' | null

const HEADING = /^(#{1,6})\s+(.*)$/
const ITEM = /^\s*([-*+]|\d+[.)])\s+(.*)$/
const FENCE = /^(```|~~~)\s*([\w+-]*)/
const RULE = /^\s*([-*_])(\s*\1){2,}\s*$/
const CONTINUATION = /^\s{2,}\S/
const DELIMITER = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/

/**
 * Cells of a table row; an escaped pipe stays in its cell.
 */
function cells(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, '').replace(/(?<!\\)\|$/, '')

  return trimmed.split(/(?<!\\)\|/).map((cell) => cell.trim().replace(/\\\|/g, '|'))
}

function alignOf(cell: string): Align {
  const left = cell.startsWith(':')
  const right = cell.endsWith(':')

  return left && right ? 'center' : right ? 'right' : left ? 'left' : null
}

/**
 * Whether the line at `index` starts a table: a row with a pipe followed
 * by a delimiter row with as many columns.
 */
function isTableStart(lines: string[], index: number): boolean {
  const head = lines[index] ?? ''
  const next = lines[index + 1] ?? ''

  return head.includes('|') && next.includes('-') && DELIMITER.test(next) && cells(head).length === cells(next).length
}

function isBlockStart(line: string): boolean {
  return HEADING.test(line) || ITEM.test(line) || FENCE.test(line) || RULE.test(line) || line.startsWith('>')
}

/**
 * Whether a line is a list item of the given kind.
 *
 * Args:
 *   line: Source line.
 *   ordered: True for numbered items, false for bullets.
 */
function isItem(line: string | undefined, ordered: boolean): boolean {
  const item = line === undefined ? null : ITEM.exec(line)

  return item !== null && /\d/.test(item[1]!) === ordered
}

/**
 * Read one list starting at `index`: its items (a blank line between
 * items of the same kind keeps the list going), indented continuation
 * lines folded into the item above, and the first number of an ordered
 * list.
 *
 * Args:
 *   lines: All lines of the body.
 *   index: Line of the first item.
 *   offset: Line number of the first line (for nested quotes).
 */
function readList(lines: string[], index: number, offset: number): { block: Block; next: number } {
  const first = ITEM.exec(lines[index]!)!
  const ordered = /\d/.test(first[1]!)
  const start = ordered ? Number.parseInt(first[1]!, 10) : 1
  const drafts: { text: string; task: boolean | null; line: number }[] = []

  let at = index

  while (at < lines.length) {
    const current = lines[at]!
    const item = ITEM.exec(current)

    if (item && /\d/.test(item[1]!) === ordered) {
      const task = taskState(current)
      const text = task === null ? item[2]! : item[2]!.replace(/^\[[ xX]\](?:\s|$)/, '')

      drafts.push({ text, task, line: offset + at })
      at += 1

      continue
    }

    if (!item && CONTINUATION.test(current) && !FENCE.test(current.trim()) && drafts.length) {
      drafts[drafts.length - 1]!.text += `\n${current.trim()}`
      at += 1

      continue
    }

    if (!current.trim()) {
      let ahead = at

      while (ahead < lines.length && !lines[ahead]!.trim()) {
        ahead += 1
      }

      if (isItem(lines[ahead], ordered)) {
        at = ahead

        continue
      }
    }

    break
  }

  const items: ListItem[] = drafts.map((draft) => ({ inline: parseInline(draft.text), task: draft.task, line: draft.line }))

  return { block: { type: 'list', ordered, start, items }, next: at }
}

/**
 * Parse a note body.
 *
 * Args:
 *   body: Markdown text.
 *   offset: Line number of the first line (for nested quotes).
 */
export function parseMarkdown(body: string, offset = 0): Block[] {
  const lines = body.split('\n')
  const blocks: Block[] = []

  let index = 0

  while (index < lines.length) {
    const line = lines[index]!

    if (!line.trim()) {
      index += 1

      continue
    }

    const fence = FENCE.exec(line)

    if (fence) {
      const close = lines.findIndex((next, at) => at > index && next.startsWith(fence[1]!))
      const end = close < 0 ? lines.length : close

      blocks.push({ type: 'code', lang: fence[2] ?? '', text: lines.slice(index + 1, end).join('\n') })
      index = end + 1

      continue
    }

    const heading = HEADING.exec(line)

    if (heading) {
      blocks.push({ type: 'heading', level: heading[1]!.length, inline: parseInline(heading[2]!.trim()) })
      index += 1

      continue
    }

    if (RULE.test(line)) {
      blocks.push({ type: 'rule' })
      index += 1

      continue
    }

    if (line.startsWith('>')) {
      const start = index

      while (index < lines.length && lines[index]!.startsWith('>')) {
        index += 1
      }

      const inner = lines.slice(start, index).map((quoted) => quoted.replace(/^>\s?/, '')).join('\n')

      blocks.push({ type: 'quote', blocks: parseMarkdown(inner, offset + start) })

      continue
    }

    if (isTableStart(lines, index)) {
      const head = cells(line)
      const align = cells(lines[index + 1]!).map(alignOf)
      const rows: Inline[][][] = []

      index += 2

      while (index < lines.length && lines[index]!.trim() && lines[index]!.includes('|')) {
        const row = cells(lines[index]!)

        rows.push(head.map((_, column) => parseInline(row[column] ?? '')))
        index += 1
      }

      blocks.push({ type: 'table', align, head: head.map((cell) => parseInline(cell)), rows })

      continue
    }

    if (ITEM.test(line)) {
      const list = readList(lines, index, offset)

      blocks.push(list.block)
      index = list.next

      continue
    }

    const start = index

    while (index < lines.length && lines[index]!.trim() && (index === start || (!isBlockStart(lines[index]!) && !isTableStart(lines, index)))) {
      index += 1
    }

    blocks.push({ type: 'paragraph', inline: parseInline(lines.slice(start, index).join('\n')) })
  }

  return blocks
}
