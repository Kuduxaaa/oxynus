import { existsSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

import type { MarkdownRenderer } from 'vitepress'

import { stripFrontmatter } from './pageMeta'

interface Heading {
  tag : string
  id  : string
}

const cache = new Map<string, { mtime: number, headings: Heading[] }>()

/**
 * Warnings collected while pages render, printed when the build ends.
 */
export const anchorWarnings: string[] = []

/**
 * Headings of an English page with the ids VitePress gives them, from
 * a parse of its source with the same renderer. Cached by file time.
 *
 * @param md   Markdown renderer.
 * @param path Absolute path of the English page.
 */
function englishHeadings(md: MarkdownRenderer, path: string): Heading[] {
  const mtime  = statSync(path).mtimeMs
  const cached = cache.get(path)

  if (cached && cached.mtime === mtime) {
    return cached.headings
  }

  const tokens   = md.parse(stripFrontmatter(readFileSync(path, 'utf-8')), {})
  const headings = tokens
    .filter((token) => token.type === 'heading_open')
    .map((token) => ({ tag: token.tag, id: token.attrGet('id') ?? '' }))

  cache.set(path, { mtime, headings })

  return headings
}

/**
 * English anchors on Russian headings.
 *
 * A Russian page under `ru/` keeps the English page's headings one for
 * one, so before the anchor plugin runs each Russian heading gets the id
 * of the English heading at the same position. Links with a fragment then
 * work in both languages and the language switch keeps the reader's
 * place. A page whose heading levels differ from the English page keeps
 * its own slugs and is reported.
 *
 * @param md     Markdown renderer from `markdown.config`.
 * @param srcDir Absolute docs/ path.
 */
export function headingAnchors(md: MarkdownRenderer, srcDir: string): void {
  md.core.ruler.before('anchor', 'kuro_heading_anchors', (state) => {
    const page = String(state.env?.relativePath ?? '')

    if (!page.startsWith('ru/')) {
      return
    }

    const source = join(srcDir, page.slice(3))

    if (!existsSync(source)) {
      return
    }

    const english = englishHeadings(md, source)
    const russian = state.tokens.filter((token) => token.type === 'heading_open')
    const matches = english.length === russian.length
      && english.every((heading, index) => heading.tag === russian[index].tag)

    if (!matches) {
      anchorWarnings.push(`${page}: ${russian.length} headings, English has ${english.length} (levels must match one for one)`)

      return
    }

    russian.forEach((token, index) => {
      if (!token.attrGet('id') && english[index].id) {
        token.attrSet('id', english[index].id)
      }
    })
  })
}
