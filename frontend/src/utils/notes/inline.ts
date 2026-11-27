/**
 * Inline Markdown into a small node tree: text, code, strong, emphasis,
 * links and note references. Nothing becomes HTML: the tree is rendered
 * by Vue as text and elements, so raw HTML in a note is shown as text.
 * Only http(s) and mailto links are links; anything else stays text.
 */

import type { NoteLinkKind } from '@/api/notesTypes'
import { isLinkKind } from './links'

export type Inline =
  | { type: 'text';   text: string }
  | { type: 'code';   text: string }
  | { type: 'strong'; children: Inline[] }
  | { type: 'em';     children: Inline[] }
  | { type: 'link';   href: string; children: Inline[] }
  | { type: 'ref';    kind: NoteLinkKind; id: number; alias: string | null }

const SAFE_URL = /^(https?:\/\/|mailto:)[^\s<>"']+$/i

/**
 * Whether a link target is allowed to become a link.
 */
export function safeHref(href: string): boolean {
  return SAFE_URL.test(href.trim())
}

type Rule = { pattern: RegExp; build: (match: RegExpExecArray) => Inline | null }

const RULES: Rule[] = [
  { pattern: /^`([^`\n]+)`/, build: (m) => ({ type: 'code', text: m[1]! }) },
  {
    pattern: /^\[\[([a-z]+):(\d+)(?:\|([^\]\n]{1,200}))?\]\]/,
    build: (m) => (isLinkKind(m[1]!) ? { type: 'ref', kind: m[1] as NoteLinkKind, id: Number(m[2]), alias: m[3] ?? null } : null),
  },
  {
    pattern: /^\[([^\]\n]+)\]\(([^)\s]+)\)/,
    build: (m) => (safeHref(m[2]!) ? { type: 'link', href: m[2]!.trim(), children: parseInline(m[1]!) } : null),
  },
  { pattern: /^\*\*([^*\n]+?)\*\*/, build: (m) => ({ type: 'strong', children: parseInline(m[1]!) }) },
  { pattern: /^__([^_\n]+?)__/, build: (m) => ({ type: 'strong', children: parseInline(m[1]!) }) },
  { pattern: /^\*([^*\n]+?)\*/, build: (m) => ({ type: 'em', children: parseInline(m[1]!) }) },
  { pattern: /^_([^_\n]+?)_(?![A-Za-z0-9])/, build: (m) => ({ type: 'em', children: parseInline(m[1]!) }) },
  {
    pattern: /^https?:\/\/[^\s<>"')\]]+/,
    build: (m) => (safeHref(m[0]) ? { type: 'link', href: m[0], children: [{ type: 'text', text: m[0] }] } : null),
  },
]

const SPECIAL = /[`[*_h]/

function pushText(nodes: Inline[], text: string): void {
  const last = nodes[nodes.length - 1]

  if (last?.type === 'text') {
    last.text += text
  } else if (text) {
    nodes.push({ type: 'text', text })
  }
}

/**
 * Parse one run of inline text.
 */
export function parseInline(source: string): Inline[] {
  const nodes: Inline[] = []

  let rest = source

  while (rest) {
    const at = rest.search(SPECIAL)

    if (at < 0) {
      pushText(nodes, rest)

      break
    }

    if (at > 0) {
      pushText(nodes, rest.slice(0, at))
      rest = rest.slice(at)
    }

    let matched = false

    for (const rule of RULES) {
      const match = rule.pattern.exec(rest)
      const node = match ? rule.build(match) : null

      if (match && node) {
        nodes.push(node)
        rest = rest.slice(match[0].length)
        matched = true

        break
      }
    }

    if (!matched) {
      pushText(nodes, rest[0]!)
      rest = rest.slice(1)
    }
  }

  return nodes
}

/**
 * A plain-text line from Markdown for lists and previews: heading,
 * quote, list and task markers, emphasis and code marks are dropped,
 * links keep their text and references show their alias or `kind id`.
 */
export function plainExcerpt(markdown: string): string {
  return markdown
    .replace(/\[\[([a-z]+):(\d+)(?:\|([^\]\n]+))?\]\]/g, (_match, kind: string, id: string, alias?: string) => alias ?? `${kind} ${id}`)
    .replace(/!?\[([^\]\n]*)\]\([^)\n]*\)/g, '$1')
    .replace(/^\s{0,3}(?:#{1,6}\s+|>\s?|[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)/gm, '')
    .replace(/^\s*(?:[-*_]\s*){3,}$/gm, '')
    .replace(/(\*\*|__|\*|_|~~|`+)(?=\S)([\s\S]*?\S)\1/g, '$2')
    .replace(/\s+/g, ' ')
    .trim()
}
