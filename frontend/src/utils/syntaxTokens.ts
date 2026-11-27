/**
 * Shared token types of the HTTP syntax highlighter.
 */

export interface Token {
  text: string
  cls:  string
}

export type BodyLanguage = 'json' | 'markup' | 'form' | 'javascript' | 'css' | 'text'

/**
 * Text as one unhighlighted token (nothing for empty text).
 */
export function plain(text: string): Token[] {
  return text ? [{ text, cls: '' }] : []
}
