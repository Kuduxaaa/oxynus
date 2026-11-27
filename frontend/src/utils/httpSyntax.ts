/**
 * Syntax highlighting and formatting for HTTP messages.
 *
 * Turns raw text into a flat list of tokens, each with a CSS class from
 * styles/syntax.css. Tokenizers are deliberately small, linear and
 * forgiving: they never throw on malformed input and fall back to plain
 * text. Very large inputs are returned as a single plain token so the
 * interface stays responsive.
 */

export interface Token {
  text: string
  cls:  string
}

export type BodyLanguage = 'json' | 'markup' | 'form' | 'javascript' | 'css' | 'text'

const HIGHLIGHT_LIMIT = 400_000

const METHOD = /^[A-Z]+$/

/**
 * Pick a body language from the media type, falling back to sniffing the
 * first non-blank character.
 */
export function detectLanguage(mime: string | null | undefined, text: string): BodyLanguage {
  const type = (mime ?? '').toLowerCase()

  if (type.includes('json')) return 'json'
  if (type.includes('html') || type.includes('xml') || type.includes('svg')) return 'markup'
  if (type.includes('x-www-form-urlencoded')) return 'form'
  if (type.includes('javascript') || type.includes('ecmascript')) return 'javascript'
  if (type.includes('css')) return 'css'

  const first = text.trimStart()[0]

  if (first === '{' || first === '[') return 'json'
  if (first === '<') return 'markup'

  return 'text'
}

/**
 * Indent JSON for the Pretty view; returns null when the text is not JSON.
 */
export function prettyJson(text: string): string | null {
  try {
    return JSON.stringify(JSON.parse(text), null, 2)
  } catch {
    return null
  }
}

/**
 * Put each tag of a compact HTML/XML document on its own indented line.
 * Text content and attribute values are kept byte for byte.
 */
export function prettyMarkup(text: string): string {
  const parts = text.replace(/>\s+</g, '><').split(/(?=<)|(?<=>)/)
  const lines: string[] = []

  let depth = 0

  for (const part of parts) {
    const piece = part.trim()

    if (!piece) {
      continue
    }

    const closing = /^<\//.test(piece)
    const opening = /^<[^!?/][^>]*[^/]?>$/.test(piece) && !/^<(br|hr|img|input|meta|link|area|base|col|embed|source|track|wbr)\b/i.test(piece)

    if (closing) {
      depth = Math.max(0, depth - 1)
    }

    lines.push(`${'  '.repeat(depth)}${piece}`)

    if (opening && !piece.endsWith('/>')) {
      depth += 1
    }
  }

  return lines.join('\n')
}

/**
 * Decode `a=1&b=two` into one `name = value` line per field.
 */
export function prettyForm(text: string): string {
  return text
    .split('&')
    .map((pair) => {
      const [name = '', value = ''] = pair.split('=')
      const decode = (part: string): string => {
        try {
          return decodeURIComponent(part.replace(/\+/g, ' '))
        } catch {
          return part
        }
      }

      return `${decode(name)} = ${decode(value)}`
    })
    .join('\n')
}

function plain(text: string): Token[] {
  return text ? [{ text, cls: '' }] : []
}

/**
 * Request line, status line and header block of an HTTP message.
 */
export function tokenizeHead(text: string): Token[] {
  if (text.length > HIGHLIGHT_LIMIT) {
    return plain(text)
  }

  const tokens: Token[] = []
  const lines = text.split('\n')

  lines.forEach((line, index) => {
    if (index > 0) {
      tokens.push({ text: '\n', cls: '' })
    }

    if (index === 0) {
      const parts = line.split(' ')

      if (/^HTTP\//.test(parts[0] ?? '')) {
        const code = parts[1] ?? ''

        tokens.push({ text: parts[0] ?? '', cls: 'tok-version' })
        tokens.push({ text: ' ', cls: '' })
        tokens.push({ text: code, cls: `tok-status tok-status-${code[0] ?? '0'}` })
        tokens.push({ text: parts.length > 2 ? ` ${parts.slice(2).join(' ')}` : '', cls: 'tok-reason' })

        return
      }

      if (METHOD.test(parts[0] ?? '')) {
        tokens.push({ text: parts[0] ?? '', cls: `tok-method tok-method-${(parts[0] ?? '').toLowerCase()}` })
        tokens.push({ text: ' ', cls: '' })
        tokens.push({ text: parts.slice(1, -1).join(' ') || parts[1] || '', cls: 'tok-target' })

        if (parts.length > 2) {
          tokens.push({ text: ` ${parts[parts.length - 1]}`, cls: 'tok-version' })
        }

        return
      }
    }

    const colon = line.indexOf(':')

    if (colon > 0) {
      tokens.push({ text: line.slice(0, colon), cls: 'tok-hname' })
      tokens.push({ text: ':', cls: 'tok-punct' })
      tokens.push({ text: line.slice(colon + 1), cls: 'tok-hval' })

      return
    }

    tokens.push(...plain(line))
  })

  return tokens
}

const JSON_TOKEN = /("(?:\\.|[^"\\])*")(\s*:)?|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|\b(true|false|null)\b|([{}[\],])/g

function tokenizeJson(text: string): Token[] {
  const tokens: Token[] = []

  let last = 0

  for (const match of text.matchAll(JSON_TOKEN)) {
    const index = match.index ?? 0

    if (index > last) {
      tokens.push({ text: text.slice(last, index), cls: '' })
    }

    if (match[1] !== undefined) {
      tokens.push({ text: match[1], cls: match[2] ? 'tok-key' : 'tok-str' })

      if (match[2]) {
        tokens.push({ text: match[2], cls: 'tok-punct' })
      }
    } else if (match[3] !== undefined) {
      tokens.push({ text: match[3], cls: 'tok-num' })
    } else if (match[4] !== undefined) {
      tokens.push({ text: match[4], cls: 'tok-bool' })
    } else {
      tokens.push({ text: match[0], cls: 'tok-punct' })
    }

    last = index + match[0].length
  }

  if (last < text.length) {
    tokens.push({ text: text.slice(last), cls: '' })
  }

  return tokens
}

const MARKUP_TOKEN = /(<!--[\s\S]*?-->)|(<\/?)([\w:.-]+)((?:\s+[\w:.@-]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?>)/g
const ATTRIBUTE = /([\w:.@-]+)(?:(\s*=\s*)("[^"]*"|'[^']*'|[^\s>]+))?/g

function tokenizeMarkup(text: string): Token[] {
  const tokens: Token[] = []

  let last = 0

  for (const match of text.matchAll(MARKUP_TOKEN)) {
    const index = match.index ?? 0

    if (index > last) {
      tokens.push({ text: text.slice(last, index), cls: 'tok-text' })
    }

    if (match[1]) {
      tokens.push({ text: match[1], cls: 'tok-comment' })
    } else {
      tokens.push({ text: match[2] ?? '', cls: 'tok-punct' })
      tokens.push({ text: match[3] ?? '', cls: 'tok-tag' })

      const attributes = match[4] ?? ''

      let cursor = 0

      for (const attribute of attributes.matchAll(ATTRIBUTE)) {
        const at = attribute.index ?? 0

        tokens.push({ text: attributes.slice(cursor, at), cls: '' })
        tokens.push({ text: attribute[1] ?? '', cls: 'tok-attr' })

        if (attribute[2]) {
          tokens.push({ text: attribute[2], cls: 'tok-punct' })
          tokens.push({ text: attribute[3] ?? '', cls: 'tok-str' })
        }

        cursor = at + attribute[0].length
      }

      tokens.push({ text: attributes.slice(cursor), cls: '' })
      tokens.push({ text: match[0].slice((match[2] ?? '').length + (match[3] ?? '').length + attributes.length), cls: 'tok-punct' })
    }

    last = index + match[0].length
  }

  if (last < text.length) {
    tokens.push({ text: text.slice(last), cls: 'tok-text' })
  }

  return tokens
}

function tokenizeForm(text: string): Token[] {
  const tokens: Token[] = []

  text.split('\n').forEach((line, index) => {
    if (index > 0) {
      tokens.push({ text: '\n', cls: '' })
    }

    const split = line.indexOf(' = ')

    if (split < 0) {
      tokens.push(...plain(line))

      return
    }

    tokens.push({ text: line.slice(0, split), cls: 'tok-key' })
    tokens.push({ text: ' = ', cls: 'tok-punct' })
    tokens.push({ text: line.slice(split + 3), cls: 'tok-str' })
  })

  return tokens
}

const SCRIPT_TOKEN = /(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|\b(\d+(?:\.\d+)?)\b|\b(const|let|var|function|return|if|else|for|while|new|class|import|export|from|async|await|true|false|null|undefined|this)\b/g

function tokenizeScript(text: string): Token[] {
  const tokens: Token[] = []

  let last = 0

  for (const match of text.matchAll(SCRIPT_TOKEN)) {
    const index = match.index ?? 0

    if (index > last) {
      tokens.push({ text: text.slice(last, index), cls: '' })
    }

    const cls = match[1] ? 'tok-comment' : match[2] ? 'tok-str' : match[3] ? 'tok-num' : 'tok-keyword'

    tokens.push({ text: match[0], cls })
    last = index + match[0].length
  }

  if (last < text.length) {
    tokens.push({ text: text.slice(last), cls: '' })
  }

  return tokens
}

/**
 * Highlight a body in the given language.
 */
export function tokenizeBody(text: string, language: BodyLanguage): Token[] {
  if (text.length > HIGHLIGHT_LIMIT) {
    return plain(text)
  }

  switch (language) {
    case 'json':
      return tokenizeJson(text)
    case 'markup':
      return tokenizeMarkup(text)
    case 'form':
      return tokenizeForm(text)
    case 'javascript':
    case 'css':
      return tokenizeScript(text)
    default:
      return plain(text)
  }
}

/**
 * Highlight a whole raw message: head with the HTTP tokenizer, body in
 * its language.
 */
export function tokenizeMessage(text: string, mime?: string | null): Token[] {
  const split = text.search(/\r?\n\r?\n/)

  if (split < 0) {
    return tokenizeHead(text)
  }

  const separator = text.slice(split).match(/^\r?\n\r?\n/)?.[0] ?? '\n\n'
  const head = text.slice(0, split)
  const body = text.slice(split + separator.length)
  const contentType = mime ?? head.match(/^content-type:\s*([^\r\n;]+)/im)?.[1]

  return [
    ...tokenizeHead(head),
    { text: separator, cls: '' },
    ...tokenizeBody(body, detectLanguage(contentType, body)),
  ]
}

/**
 * Classic 16-bytes-per-line hex dump with offsets and an ASCII column.
 */
export function hexDump(bytes: Uint8Array, limit = 64 * 1024): string {
  const lines: string[] = []
  const end = Math.min(bytes.length, limit)

  for (let offset = 0; offset < end; offset += 16) {
    const row = bytes.subarray(offset, Math.min(offset + 16, end))
    const hex = Array.from(row, (byte) => byte.toString(16).padStart(2, '0'))
    const ascii = Array.from(row, (byte) => (byte >= 0x20 && byte < 0x7f ? String.fromCharCode(byte) : '.')).join('')
    const left = hex.slice(0, 8).join(' ')
    const right = hex.slice(8).join(' ')

    lines.push(`${offset.toString(16).padStart(8, '0')}  ${left.padEnd(23)}  ${right.padEnd(23)}  ${ascii}`)
  }

  if (bytes.length > end) {
    lines.push(`… ${bytes.length - end} more bytes`)
  }

  return lines.join('\n')
}
