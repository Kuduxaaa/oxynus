/**
 * Code highlighting for notes, in the app's syntax palette (`tok-*`
 * classes from styles/syntax.css). Fenced code blocks name a language
 * (```js, ```python, ```http …); the grammar is loaded on demand from
 * @codemirror/language-data. The live editor and the reading view use
 * the same tag-to-class mapping, so code looks identical in both.
 */

import { LanguageDescription, syntaxHighlighting } from '@codemirror/language'
import { languages } from '@codemirror/language-data'
import { highlightCode, tagHighlighter, tags } from '@lezer/highlight'
import type { TextPiece } from '@/utils/secrets'

export const codeHighlighter = tagHighlighter([
  { tag: [tags.keyword, tags.controlKeyword, tags.operatorKeyword, tags.definitionKeyword, tags.moduleKeyword], class: 'tok-keyword' },
  { tag: [tags.string, tags.special(tags.string), tags.regexp, tags.character], class: 'tok-str' },
  { tag: [tags.number, tags.integer, tags.float], class: 'tok-num' },
  { tag: [tags.bool, tags.null, tags.atom], class: 'tok-bool' },
  { tag: [tags.comment, tags.lineComment, tags.blockComment, tags.docComment], class: 'tok-comment' },
  { tag: [tags.propertyName, tags.attributeName, tags.labelName], class: 'tok-key' },
  { tag: [tags.tagName, tags.typeName, tags.className, tags.namespace], class: 'tok-tag' },
  { tag: [tags.function(tags.variableName), tags.function(tags.propertyName), tags.macroName], class: 'tok-attr' },
  { tag: [tags.punctuation, tags.bracket, tags.separator, tags.operator], class: 'tok-punct' },
])

/**
 * Highlighting inside the live editor's fenced code blocks.
 */
export const liveCodeHighlight = syntaxHighlighting(codeHighlighter)

/**
 * The grammar for a fence's language name, or null when it is unknown.
 */
export function findLanguage(name: string): LanguageDescription | null {
  return name.trim() ? LanguageDescription.matchLanguageName(languages, name.trim(), true) : null
}

/**
 * Highlight a code block into pieces with `tok-*` classes; plain pieces
 * when the language is unknown. Grammars load on first use.
 */
export async function highlightPieces(code: string, lang: string): Promise<TextPiece[]> {
  const description = findLanguage(lang)

  if (!description) {
    return [{ text: code, cls: '' }]
  }

  const support = description.support ?? await description.load()
  const pieces: TextPiece[] = []

  highlightCode(
    code,
    support.language.parser.parse(code),
    codeHighlighter,
    (text, classes) => pieces.push({ text, cls: classes }),
    () => pieces.push({ text: '\n', cls: '' }),
  )

  return pieces
}

export { languages }
