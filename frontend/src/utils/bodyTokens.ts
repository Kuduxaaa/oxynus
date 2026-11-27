/**
 * Tokenizers for message bodies: JSON, HTML/XML markup, form data and
 * script or stylesheet text. Small, linear and forgiving; they never
 * throw on malformed input.
 */

import { plain, type Token } from './syntaxTokens'

const JSON_TOKEN = /("(?:\\.|[^"\\])*")(\s*:)?|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|\b(true|false|null)\b|([{}[\],])/g

export function tokenizeJson(text: string): Token[] {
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

export function tokenizeMarkup(text: string): Token[] {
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

export function tokenizeForm(text: string): Token[] {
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

export function tokenizeScript(text: string): Token[] {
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
