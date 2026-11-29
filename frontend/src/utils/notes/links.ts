/**
 * Note references (`[[kind:id]]`, `[[kind:id|text]]`), mirroring the
 * backend parser in `app/core/notes/links.py`: references inside fenced
 * code blocks and inline code are text, and only known kinds count.
 */

import type { NoteLinkKind } from '@/api/notesTypes'

export const LINK_KINDS: { kind: NoteLinkKind; label: string }[] = [
  { kind: 'flow',     label: 'Request' },
  { kind: 'finding',  label: 'Finding' },
  { kind: 'target',   label: 'Target' },
  { kind: 'note',     label: 'Note' },
  { kind: 'scan',     label: 'Scan' },
  { kind: 'payloads', label: 'Payloads' },
  { kind: 'attack',   label: 'Attack' },
  { kind: 'repeater', label: 'Repeater tab' },
  { kind: 'comparison', label: 'Comparison' },
  { kind: 'asset',    label: 'Asset' },
  { kind: 'file',     label: 'File' },
]

const KIND_SET = new Set<string>(LINK_KINDS.map((item) => item.kind))

const REF = /\[\[([a-z]+):(\d+)(?:\|([^\]\n]{1,200}))?\]\]/g

export interface ParsedRef {
  kind:  NoteLinkKind
  id:    number
  alias: string | null
  start: number
  end:   number
}

/**
 * Whether a name is a reference kind the backend resolves.
 */
export function isLinkKind(kind: string): kind is NoteLinkKind {
  return KIND_SET.has(kind)
}

/**
 * Offsets of code (fenced blocks and inline spans) where references are
 * plain text.
 */
export function codeRanges(body: string): [number, number][] {
  const ranges: [number, number][] = []
  const fence = /^(```|~~~)[^\n]*\n[\s\S]*?(?:^\1[^\n]*$|(?![\s\S]))/gm

  for (const match of body.matchAll(fence)) {
    ranges.push([match.index ?? 0, (match.index ?? 0) + match[0].length])
  }

  for (const match of body.matchAll(/`[^`\n]+`/g)) {
    const start = match.index ?? 0

    if (!ranges.some(([from, to]) => start >= from && start < to)) {
      ranges.push([start, start + match[0].length])
    }
  }

  return ranges
}

/**
 * Every reference in a body, in order, outside code.
 */
export function parseRefs(body: string): ParsedRef[] {
  const code = codeRanges(body)
  const refs: ParsedRef[] = []

  for (const match of body.matchAll(REF)) {
    const start = match.index ?? 0

    if (!isLinkKind(match[1]!) || code.some(([from, to]) => start >= from && start < to)) {
      continue
    }

    refs.push({ kind: match[1] as NoteLinkKind, id: Number(match[2]), alias: match[3] ?? null, start, end: start + match[0].length })
  }

  return refs
}

/**
 * The text of a reference, with an optional alias (characters the
 * syntax cannot hold are dropped from it).
 */
export function formatRef(kind: NoteLinkKind, id: number, alias?: string | null): string {
  const text = (alias ?? '').replace(/[\]\n|]/g, ' ').trim().slice(0, 200)

  return text ? `[[${kind}:${id}|${text}]]` : `[[${kind}:${id}]]`
}

export interface LinkQuery {
  start: number
  kind:  NoteLinkKind | null
  query: string
}

/**
 * The reference being typed just before the caret (`[[`, `[[fin`,
 * `[[finding:sto`), for autocomplete; null when the caret is not in one.
 */
export function linkQueryAt(text: string, caret: number): LinkQuery | null {
  const before = text.slice(0, caret)
  const open = before.lastIndexOf('[[')

  if (open < 0 || before.slice(open).includes(']]') || before.slice(open).includes('\n')) {
    return null
  }

  const lineStart = before.lastIndexOf('\n') + 1
  const ticks = (before.slice(lineStart, open).match(/`/g) ?? []).length

  if (ticks % 2 === 1 || codeRanges(text).some(([from, to]) => open >= from && open < to)) {
    return null
  }

  const typed = before.slice(open + 2)
  const colon = typed.indexOf(':')

  if (colon < 0) {
    return { start: open, kind: null, query: typed }
  }

  const kind = typed.slice(0, colon)

  return { start: open, kind: isLinkKind(kind) ? kind : null, query: typed.slice(colon + 1) }
}
