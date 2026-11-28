import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import type { HeadConfig, PageData, SiteConfig, TransformContext } from 'vitepress'

/**
 * What the build learns about each page, kept for the Markdown exports.
 */
export interface PageMeta {
  title       : string
  description : string
  frontmatter : Record<string, any>
  source      : string
}

/**
 * Page metadata by path relative to docs/, filled while pages render and
 * read when the build ends.
 */
export const pageMeta = new Map<string, PageMeta>()

/**
 * Published site URL, with a trailing slash.
 */
export const siteUrl = 'https://kuduxaaa.github.io/phantom-framework/'

/**
 * Clean URL path of a page, relative to the site root: `notes`,
 * `roadmap/` for `roadmap/index.md`, empty for the home page.
 *
 * @param relativePath Page path relative to docs/.
 */
export function cleanPath(relativePath: string): string {
  return relativePath.replace(/(^|\/)index\.md$/, '$1').replace(/\.md$/, '')
}

/**
 * Remove a leading YAML frontmatter block.
 *
 * @param source Markdown source.
 */
export function stripFrontmatter(source: string): string {
  return source.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, '')
}

/**
 * Plain text of an inline Markdown fragment.
 *
 * @param markdown Inline Markdown.
 */
export function plainText(markdown: string): string {
  return markdown
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/[`*]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

/**
 * Title without leading emoji or symbols.
 *
 * @param title Title inferred from the first heading.
 */
export function cleanTitle(title: string): string {
  return title.replace(/^[^\p{L}\p{N}]+/u, '').trim()
}

/**
 * First prose paragraph of a page, shortened for a meta description.
 *
 * @param source Markdown source without frontmatter.
 */
export function describe(source: string): string {
  const paragraphs = source.split(/\r?\n\s*\r?\n/)
  let inFence      = false

  for (const block of paragraphs) {
    const fences = (block.match(/^\s*(```|~~~)/gm) ?? []).length

    if (inFence || fences > 0) {
      inFence = (fences % 2 === 1) !== inFence

      continue
    }

    const text = block.trim()

    if (!text || /^(#|\||[-*+] |\d+\. |:::|>|<|!\[)/.test(text) || /^\*\*[^*]+:\*\*/.test(text)) {
      continue
    }

    const plain = plainText(text)

    if (plain.length < 40) {
      continue
    }

    return plain.length > 200 ? `${plain.slice(0, 197).replace(/\s+\S*$/, '')}…` : plain
  }

  return ''
}

/**
 * Fill each page's description from its first paragraph when frontmatter
 * gives none, strip emoji from inferred titles, and remember the page for
 * llms.txt and the Markdown copies.
 *
 * @param pageData Page data VitePress built.
 * @param context  Transform context with the site config.
 */
export function transformPageData(pageData: PageData, context: { siteConfig: SiteConfig }): Partial<PageData> {
  const source      = readFileSync(join(context.siteConfig.srcDir, pageData.relativePath), 'utf-8')
  const body        = stripFrontmatter(source)
  const title       = cleanTitle(pageData.title)
  const description = pageData.description || describe(body) || context.siteConfig.site.description

  pageMeta.set(pageData.relativePath, { title, description, frontmatter: pageData.frontmatter, source: body })

  return { title, description }
}

/**
 * Per-page head tags: canonical URL, the Markdown alternate, and Open
 * Graph title, description and URL.
 *
 * @param context Head transform context.
 */
export function transformHead(context: TransformContext): HeadConfig[] {
  const relativePath = context.pageData.relativePath

  if (!relativePath || context.pageData.isNotFound) {
    return []
  }

  const url      = `${siteUrl}${cleanPath(relativePath)}`
  const markdown = `${context.siteConfig.site.base}${relativePath}`

  return [
    ['link', { rel: 'canonical', href: url }],
    ['link', { rel: 'alternate', type: 'text/markdown', href: markdown, title: 'This page as Markdown' }],
    ['meta', { property: 'og:type', content: 'article' }],
    ['meta', { property: 'og:url', content: url }],
    ['meta', { property: 'og:title', content: context.title }],
    ['meta', { property: 'og:description', content: context.description }],
  ]
}
