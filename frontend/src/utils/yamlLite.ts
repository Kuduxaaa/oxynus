/**
 * Read the YAML subset signature templates are written in, for display
 * only: block maps, block lists (including lists of maps), folded (`>`)
 * and literal (`|`) block scalars, quoted and plain scalars, and flow
 * lists of scalars. The backend stays the authority; anything this reader
 * does not understand comes back as plain text instead of failing.
 */

export type YamlValue = string | number | boolean | null | YamlValue[] | { [key: string]: YamlValue }

/**
 * An unquoted scalar kept as written (`1.0`, `true`, `GET`), so a document
 * read for editing is written back without changing its numbers or flags.
 */
export class Plain {
  constructor(readonly text: string) {}
}

export type DocValue = string | Plain | null | DocValue[] | { [key: string]: DocValue }

type ScalarReader = (raw: string) => YamlValue | DocValue

interface Line {
  indent: number
  text:   string
}

const KEY = /^([A-Za-z0-9_.\-]+|"[^"]*"|'[^']*'):(?:\s+(.*))?$/

/**
 * Remove a trailing ` # comment` outside quotes.
 */
export function stripComment(text: string): string {
  let quote: string | null = null

  for (let index = 0; index < text.length; index += 1) {
    const char = text[index]!

    if (quote) {
      if (char === '\\' && quote === '"') {
        index += 1
      } else if (char === quote) {
        quote = null
      }
    } else if (char === '"' || char === "'") {
      quote = char
    } else if (char === '#' && (index === 0 || /\s/.test(text[index - 1]!))) {
      return text.slice(0, index).trimEnd()
    }
  }

  return text
}

/**
 * Value of a scalar written on one line.
 */
export function scalar(raw: string): YamlValue {
  const text = stripComment(raw).trim()

  if (text.startsWith('"') && text.endsWith('"') && text.length >= 2) {
    try {
      return JSON.parse(text.replace(/\\\\|\\'/g, (escape) => (escape === "\\'" ? "'" : escape))) as string
    } catch {
      return text.slice(1, -1)
    }
  }

  if (text.startsWith("'") && text.endsWith("'") && text.length >= 2) {
    return text.slice(1, -1).replace(/''/g, "'")
  }

  if (text.startsWith('[') && text.endsWith(']')) {
    const inner = text.slice(1, -1).trim()

    return inner ? inner.split(/,(?=(?:[^"']|"[^"]*"|'[^']*')*$)/).map((part) => scalar(part)) : []
  }

  if (text === 'true' || text === 'false') {
    return text === 'true'
  }

  if (text === 'null' || text === '~' || text === '') {
    return null
  }

  return /^-?\d+(\.\d+)?$/.test(text) ? Number(text) : text
}

/**
 * Like `scalar`, but unquoted values stay as written (`Plain`).
 */
export function rawScalar(raw: string): DocValue {
  const text = stripComment(raw).trim()

  if ((text.startsWith('"') || text.startsWith("'")) && text.length >= 2 && text.endsWith(text[0]!)) {
    return scalar(text) as string
  }

  if (text.startsWith('[') && text.endsWith(']')) {
    const inner = text.slice(1, -1).trim()

    return inner ? inner.split(/,(?=(?:[^"']|"[^"]*"|'[^']*')*$)/).map((part) => rawScalar(part)) : []
  }

  return text === '' ? null : new Plain(text)
}

class Reader {
  private index = 0

  constructor(
    private readonly lines: Line[],
    private readonly read: ScalarReader = scalar,
  ) {}

  private peek(): Line | undefined {
    while (this.lines[this.index]?.text === '') {
      this.index += 1
    }

    return this.lines[this.index]
  }

  /**
   * Read the node that starts at the current line with the given indent.
   */
  node(indent: number): YamlValue {
    const line = this.peek()

    if (!line || line.indent < indent) {
      return null
    }

    return line.text.startsWith('- ') || line.text === '-' ? this.list(line.indent) : this.map(line.indent)
  }

  private list(indent: number): YamlValue[] {
    const items: YamlValue[] = []

    for (let line = this.peek(); line && line.indent === indent && (line.text.startsWith('- ') || line.text === '-'); line = this.peek()) {
      const rest = line.text.slice(1).trimStart()

      this.index += 1

      if (!rest) {
        items.push(this.node(indent + 1))
      } else if (KEY.test(rest)) {
        this.lines.splice(this.index, 0, { indent: indent + 2, text: rest })
        items.push(this.map(indent + 2))
      } else {
        items.push(this.read(rest) as YamlValue)
      }
    }

    return items
  }

  private map(indent: number): { [key: string]: YamlValue } {
    const result: { [key: string]: YamlValue } = {}

    for (let line = this.peek(); line && line.indent === indent && !line.text.startsWith('- '); line = this.peek()) {
      const match = KEY.exec(line.text)

      this.index += 1

      if (!match) {
        continue
      }

      const key = match[1]!.replace(/^["']|["']$/g, '')
      const value = (match[2] ?? '').trim()

      if (/^[>|][+-]?$/.test(value)) {
        result[key] = this.block(indent, value.startsWith('>'))
      } else if (value) {
        result[key] = this.read(value) as YamlValue
      } else {
        const next = this.peek()
        const nested = next && (next.indent > indent || (next.indent === indent && next.text.startsWith('- ')))

        result[key] = nested ? this.node(next.indent) : null
      }
    }

    return result
  }

  private block(indent: number, folded: boolean): string {
    const parts: string[] = []

    let base = -1

    for (let line = this.lines[this.index]; line && (line.text === '' || line.indent > indent); line = this.lines[this.index]) {
      if (line.text !== '' && base < 0) {
        base = line.indent
      }

      parts.push(line.text === '' ? '' : ' '.repeat(Math.max(0, line.indent - base)) + line.text)
      this.index += 1
    }

    while (parts.length && parts[parts.length - 1] === '') {
      parts.pop()
    }

    return folded ? parts.join('\n').replace(/([^\n])\n(?!\n)/g, '$1 ').trim() : parts.join('\n')
  }
}

function lines(source: string): Line[] {
  const out: Line[] = []

  for (const raw of source.replace(/\r\n/g, '\n').split('\n')) {
    const trimmed = raw.trim()

    if (!trimmed.startsWith('#')) {
      out.push({ indent: raw.length - raw.trimStart().length, text: trimmed })
    }
  }

  return out
}

/**
 * Parse a document; returns null when it is empty.
 */
export function parseYaml(source: string): YamlValue {
  const read = lines(source)
  const first = read.find((line) => line.text !== '')

  return first ? new Reader(read).node(first.indent) : null
}

/**
 * Parse a document for editing: unquoted scalars are kept as `Plain` so
 * writing it back keeps them exactly as they were.
 */
export function parseYamlDoc(source: string): DocValue {
  const read = lines(source)
  const first = read.find((line) => line.text !== '')

  return first ? (new Reader(read, rawScalar).node(first.indent) as DocValue) : null
}
