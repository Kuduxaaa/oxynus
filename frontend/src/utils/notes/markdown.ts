/**
 * Block-level Markdown into a node tree for the note preview: headings,
 * paragraphs (line breaks kept), lists with task items (carrying their
 * source line so a click can toggle them), fenced code, quotes and rules.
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
  | { type: 'list';      ordered: boolean; items: ListItem[] }
  | { type: 'code';      lang: string; text: string }
  | { type: 'quote';     blocks: Block[] }
  | { type: 'rule' }

const HEADING = /^(#{1,6})\s+(.*)$/
const ITEM = /^\s*([-*+]|\d+[.)])\s+(.*)$/
const FENCE = /^(```|~~~)\s*([\w+-]*)/
const RULE = /^\s*([-*_])(\s*\1){2,}\s*$/

function isBlockStart(line: string): boolean {
  return HEADING.test(line) || ITEM.test(line) || FENCE.test(line) || RULE.test(line) || line.startsWith('>')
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

    const item = ITEM.exec(line)

    if (item) {
      const ordered = /\d/.test(item[1]!)
      const items: ListItem[] = []

      while (index < lines.length) {
        const current = ITEM.exec(lines[index]!)

        if (!current || /\d/.test(current[1]!) !== ordered) {
          break
        }

        const task = taskState(lines[index]!)
        const text = task === null ? current[2]! : current[2]!.replace(/^\[[ xX]\](?:\s|$)/, '')

        items.push({ inline: parseInline(text), task, line: offset + index })
        index += 1
      }

      blocks.push({ type: 'list', ordered, items })

      continue
    }

    const start = index

    while (index < lines.length && lines[index]!.trim() && (index === start || !isBlockStart(lines[index]!))) {
      index += 1
    }

    blocks.push({ type: 'paragraph', inline: parseInline(lines.slice(start, index).join('\n')) })
  }

  return blocks
}
