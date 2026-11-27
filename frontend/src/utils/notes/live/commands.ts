/**
 * Block commands for the note editor, shared by the `/` menu and the
 * selection toolbar: headings, lists, tasks, quotes, code blocks,
 * dividers and links. Each one edits the Markdown source; the live view
 * renders the result.
 */

import { EditorSelection } from '@codemirror/state'
import type { EditorView } from '@codemirror/view'

export interface SlashCommand {
  id:       string
  label:    string
  hint:     string
  keywords: string
  run:      (view: EditorView, from: number, to: number) => void
}

const LINE_PREFIX = /^(\s*)(#{1,6}\s+|>\s?|[-*+]\s+\[[ xX]\]\s+|[-*+]\s+|\d+[.)]\s+)?/

/**
 * Replace a line's block marker with another (or remove it when the line
 * already has that marker), keeping its text.
 */
export function setLinePrefix(view: EditorView, prefix: string): void {
  const { state } = view
  const lines = new Set<number>()

  for (const range of state.selection.ranges) {
    for (let at = state.doc.lineAt(range.from).number; at <= state.doc.lineAt(range.to).number; at += 1) {
      lines.add(at)
    }
  }

  const changes = [...lines].map((number) => {
    const line = state.doc.line(number)
    const match = LINE_PREFIX.exec(line.text)!
    const current = match[2] ?? ''
    const next = current.trim() === prefix.trim() ? '' : prefix

    return { from: line.from + match[1]!.length, to: line.from + match[1]!.length + current.length, insert: next }
  })

  view.dispatch({ changes, userEvent: 'input' })
  view.focus()
}

/**
 * Replace the typed `/command` with text and put the caret at `caret`
 * characters into it (the end by default).
 */
function replaceWith(view: EditorView, from: number, to: number, text: string, caret = text.length): void {
  view.dispatch({ changes: { from, to, insert: text }, selection: EditorSelection.cursor(from + caret), userEvent: 'input' })
  view.focus()
}

function prefixCommand(id: string, label: string, hint: string, keywords: string, prefix: string): SlashCommand {
  return { id, label, hint, keywords, run: (view, from, to) => replaceWith(view, from, to, prefix) }
}

export const SLASH_COMMANDS: SlashCommand[] = [
  prefixCommand('h1', 'Heading 1', 'Big section title', 'title h1 heading', '# '),
  prefixCommand('h2', 'Heading 2', 'Section', 'h2 heading subtitle', '## '),
  prefixCommand('h3', 'Heading 3', 'Subsection', 'h3 heading', '### '),
  prefixCommand('task', 'Task list', 'Checkbox you can tick', 'todo checkbox task check', '- [ ] '),
  prefixCommand('bullet', 'Bulleted list', 'Simple list', 'bullet list ul', '- '),
  prefixCommand('number', 'Numbered list', 'Ordered steps', 'numbered ordered list ol steps', '1. '),
  prefixCommand('quote', 'Quote', 'Hypothesis or citation', 'quote blockquote callout', '> '),
  {
    id:       'code',
    label:    'Code block',
    hint:     'Highlighted code, e.g. js, python, http',
    keywords: 'code fence snippet pre',
    run:      (view, from, to) => replaceWith(view, from, to, '```\n\n```', 3),
  },
  {
    id:       'divider',
    label:    'Divider',
    hint:     'A thin line between sections',
    keywords: 'divider rule hr line separator',
    run:      (view, from, to) => replaceWith(view, from, to, '---\n'),
  },
  {
    id:       'link',
    label:    'Link to…',
    hint:     'A request, finding, target, note…',
    keywords: 'link reference mention request finding target note',
    run:      (view, from, to) => replaceWith(view, from, to, '[['),
  },
]

/**
 * Commands matching what was typed after `/`.
 */
export function matchSlash(query: string): SlashCommand[] {
  const needle = query.trim().toLowerCase()

  if (!needle) {
    return SLASH_COMMANDS
  }

  return SLASH_COMMANDS.filter((command) => command.label.toLowerCase().includes(needle) || command.keywords.includes(needle))
}

/**
 * The `/command` being typed at the start of a line (only spaces before
 * it), or null.
 */
export function slashQueryAt(lineText: string, column: number): { offset: number; query: string } | null {
  const match = /^(\s*)\/([\w ]{0,24})$/.exec(lineText.slice(0, column))

  return match ? { offset: match[1]!.length, query: match[2]! } : null
}
