/**
 * Write a document read with `parseYamlDoc` back as YAML, deterministically
 * and in the style of the shipped signature templates: two-space indent,
 * lists indented under their key, a blank line before top-level blocks,
 * the description as a folded block, keys in their existing order.
 *
 * Unquoted scalars (`Plain`) are written exactly as they were read and
 * strings (quoted in the source, or set by the builder) stay quoted, so a
 * document reads back as the same tree. A string that spans lines is a
 * literal block, a long description a folded one. Comments are not kept;
 * callers say so before writing.
 */

import { Plain, type DocValue } from './yamlLite'

type DocMap = { [key: string]: DocValue }

const SAFE_KEY = /^[A-Za-z0-9_.-]+$/
const FOLD_WIDTH = 76

function isMap(value: DocValue): value is DocMap {
  return value !== null && typeof value === 'object' && !Array.isArray(value) && !(value instanceof Plain)
}

function isBlock(value: DocValue): boolean {
  return Array.isArray(value) ? value.length > 0 : isMap(value) ? Object.keys(value).length > 0 : false
}

function key(name: string): string {
  return SAFE_KEY.test(name) ? name : JSON.stringify(name)
}

/**
 * Whether a string can be folded without changing its value (no line of
 * the fold may start with `#`, which the reader treats as a comment).
 */
function foldable(text: string): boolean {
  return text.length > FOLD_WIDTH && !/\n|\t| {2}|^\s|\s$|^#| #/.test(text)
}

function fold(text: string, pad: string): string[] {
  const lines: string[] = []

  let line = ''

  for (const word of text.split(' ')) {
    if (line && line.length + word.length + 1 > FOLD_WIDTH) {
      lines.push(pad + line)
      line = word
    } else {
      line = line ? `${line} ${word}` : word
    }
  }

  return [...lines, pad + line]
}

/**
 * Lines for a scalar placed after `prefix` (e.g. `key:` or `-`).
 */
function scalarLines(value: string | Plain | null, prefix: string, pad: string, folded: boolean): string[] {
  if (value === null) {
    return [prefix]
  }

  if (value instanceof Plain) {
    return [`${prefix} ${value.text}`]
  }

  const lines = value.split('\n')

  if (lines.length > 1 && !/^\s/.test(value) && !lines.some((line) => /\s$/.test(line) || line.trimStart().startsWith('#'))) {
    return [`${prefix} |-`, ...lines.map((line) => (line ? pad + line : ''))]
  }

  if (folded && foldable(value)) {
    return [`${prefix} >`, ...fold(value, pad)]
  }

  return [`${prefix} ${JSON.stringify(value)}`]
}

function listLines(items: DocValue[], indent: number): string[] {
  const pad = ' '.repeat(indent)
  const out: string[] = []

  for (const item of items) {
    if (isMap(item) && Object.keys(item).length) {
      const [first, ...rest] = mapLines(item, indent + 2, false)

      out.push(`${pad}- ${first!.trimStart()}`, ...rest)
    } else if (Array.isArray(item) && item.length) {
      out.push(`${pad}-`, ...listLines(item, indent + 2))
    } else if (isMap(item) || Array.isArray(item)) {
      out.push(`${pad}- ${Array.isArray(item) ? '[]' : '{}'}`)
    } else {
      out.push(...scalarLines(item, `${pad}-`, ' '.repeat(indent + 2), false))
    }
  }

  return out
}

function mapLines(map: DocMap, indent: number, top: boolean): string[] {
  const pad = ' '.repeat(indent)
  const out: string[] = []

  Object.entries(map).forEach(([name, value], index) => {
    const prefix = `${pad}${key(name)}:`

    if (top && index > 0 && (isBlock(value) || (typeof value === 'string' && (value.includes('\n') || foldable(value))))) {
      out.push('')
    }

    if (Array.isArray(value)) {
      out.push(...(value.length ? [prefix, ...listLines(value, indent + 2)] : [`${prefix} []`]))
    } else if (isMap(value)) {
      out.push(...(Object.keys(value).length ? [prefix, ...mapLines(value, indent + 2, false)] : [`${prefix} {}`]))
    } else {
      out.push(...scalarLines(value, prefix, ' '.repeat(indent + 2), name === 'description'))
    }
  })

  return out
}

/**
 * The document as YAML text, ending with a newline.
 */
export function emitYaml(doc: DocValue): string {
  if (isMap(doc)) {
    return `${mapLines(doc, 0, true).join('\n')}\n`
  }

  return Array.isArray(doc) ? `${listLines(doc, 0).join('\n')}\n` : `${scalarLines(doc, '', '  ', false)[0]!.trim()}\n`
}
