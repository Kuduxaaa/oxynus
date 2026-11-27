/**
 * Syntax highlighting and formatting for HTTP messages.
 *
 * Turns raw text into a flat list of tokens, each with a CSS class from
 * styles/syntax.css. Tokenizers are deliberately small, linear and
 * forgiving: they never throw on malformed input and fall back to plain
 * text. Very large inputs are returned as a single plain token so the
 * interface stays responsive.
 */

export type { BodyLanguage, Token } from './syntaxTokens'
export { detectLanguage, prettyForm, prettyJson, prettyMarkup } from './httpFormat'

const HIGHLIGHT_LIMIT = 400_000

const METHOD = /^[A-Z]+$/

import { detectLanguage } from './httpFormat'
import { tokenizeForm, tokenizeJson, tokenizeMarkup, tokenizeScript } from './bodyTokens'
import { plain, type BodyLanguage, type Token } from './syntaxTokens'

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
