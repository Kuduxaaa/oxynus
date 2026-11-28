import { copyFileSync, mkdirSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

import type { DefaultTheme, SiteConfig } from 'vitepress'

import { buildRoadmap } from '../roadmap/load'
import { llmsLabels } from './llmsLabels'
import { homeMarkdown, roadmapMarkdown } from './llmsPages'
import { cleanPath, pageMeta, plainText, siteUrl } from './pageMeta'

import type { LlmsLang } from './llmsLabels'

/**
 * Where each language's pages and exports live: English under en/,
 * Russian under ru/. The site root also keeps llms.txt and
 * llms-full.txt as English copies, for tools that look there.
 */
const prefix: Record<LlmsLang, string> = { en: 'en/', ru: 'ru/' }

const languages: LlmsLang[] = ['en', 'ru']

/**
 * Language of a page from its published path (`en/…` or `ru/…`).
 *
 * @param relativePath Published page path.
 */
export function pageLang(relativePath: string): LlmsLang {
  return relativePath.startsWith('ru/') ? 'ru' : 'en'
}

/**
 * Plain Markdown for one page: frontmatter-driven pages (home, roadmap
 * overview, in either language) are rendered from their data, custom
 * containers become blockquotes with a bold title.
 *
 * @param relativePath Page path relative to docs/.
 * @param srcDir       Absolute docs/ path.
 */
export function pageMarkdown(relativePath: string, srcDir: string): string {
  const meta   = pageMeta.get(relativePath)
  const lang   = pageLang(relativePath)
  const labels = llmsLabels(lang)
  const page   = relativePath.slice(prefix[lang].length)

  if (!meta) {
    return ''
  }

  if (page === 'index.md') {
    return homeMarkdown(meta.frontmatter, siteUrl, labels)
  }

  if (page === 'roadmap/index.md') {
    const folder = join(srcDir, 'roadmap')
    const files  = readdirSync(folder).map((file) => join(folder, file))

    return roadmapMarkdown(buildRoadmap(files), siteUrl, labels)
  }

  return containersToQuotes(meta.source).trim() + '\n'
}

/**
 * Rewrite `::: type Title` containers as blockquotes.
 *
 * @param source Markdown without frontmatter.
 */
export function containersToQuotes(source: string): string {
  const out: string[] = []
  let inside          = false
  let inFence         = false

  source.split(/\r?\n/).forEach((line) => {
    if (/^\s*(```|~~~)/.test(line)) {
      inFence = !inFence
    }

    const open = !inFence && /^:::\s*(\w+)\s*(.*)$/.exec(line)

    if (open && !inside) {
      const title = open[2] || open[1].charAt(0).toUpperCase() + open[1].slice(1)

      out.push(`> **${title}**`, '>')
      inside = true

      return
    }

    if (!inFence && inside && /^:::\s*$/.test(line)) {
      inside = false

      return
    }

    out.push(inside ? `> ${line}`.trimEnd() : line)
  })

  return out.join('\n')
}

/**
 * The llms.txt index of one language: title, summary, a pointer to the
 * other language, then every published page grouped like that
 * language's sidebar, each as an absolute `.md` URL with a one-line note.
 * Pages of another language in the sidebar (the Russian sidebar links
 * English-only pages) are marked as such.
 *
 * @param sidebar Sidebar groups of the language.
 * @param lang    Index language.
 */
export function llmsIndex(sidebar: DefaultTheme.SidebarItem[], lang: LlmsLang): string {
  const labels = llmsLabels(lang)
  const other  = lang === 'en' ? 'ru' : 'en'

  const lines = [
    `# ${labels.title}`,
    '',
    `> ${labels.summary}`,
    '',
    labels.everyPage(`${siteUrl}${prefix[lang]}llms-full.txt`),
    '',
    labels.otherLang(`${siteUrl}${prefix[other]}llms.txt`),
    '',
    `## ${labels.start}`,
    '',
    entry(`${prefix[lang]}index.md`, labels.overview, lang),
  ]

  sidebar.forEach((group) => {
    lines.push('', `## ${plainText(group.text ?? '')}`, '')

    flatten(group.items ?? []).forEach((item) => {
      const relativePath = item.link ? sourcePath(item.link) : ''

      if (pageMeta.has(relativePath)) {
        lines.push(entry(relativePath, item.text ?? '', lang))
      }
    })
  })

  return lines.join('\n') + '\n'
}

/**
 * Sidebar items in reading order, with nested items after their parent.
 *
 * @param items Items of one sidebar group.
 */
function flatten(items: DefaultTheme.SidebarItem[]): DefaultTheme.SidebarItem[] {
  return items.flatMap((item) => [item, ...flatten(item.items ?? [])])
}

/**
 * One llms.txt list line, with a note when the page is in another
 * language than the index.
 *
 * @param relativePath Page path relative to docs/.
 * @param label        Link text, possibly with sidebar markup.
 * @param lang         Index language.
 */
function entry(relativePath: string, label: string, lang: LlmsLang): string {
  const description = plainText(pageMeta.get(relativePath)?.description ?? '')
  const text        = label.replace(/<[^>]+>[^<]*<\/[^>]+>/g, '').replace(/<[^>]+>/g, '').trim()
  const foreign     = pageLang(relativePath) !== lang ? llmsLabels(lang).english : ''

  return `- [${text}${foreign}](${siteUrl}${relativePath})${description ? `: ${description}` : ''}`
}

/**
 * Source file path for a sidebar link: `/notes` → `notes.md`,
 * `/roadmap/` → `roadmap/index.md`, `/ru/skills/` → `ru/skills/index.md`.
 *
 * @param link Sidebar link.
 */
function sourcePath(link: string): string {
  const path = link.replace(/^\//, '')

  return path === '' || path.endsWith('/') ? `${path}index.md` : `${path}.md`
}

/**
 * Write the Markdown copy of every page, and per language llms.txt and
 * llms-full.txt, into the build output under each page's published path
 * (en/…, ru/…), plus English copies of llms.txt and llms-full.txt at the
 * root.
 *
 * @param siteConfig Resolved site config at build end.
 */
export function writeLlmsFiles(siteConfig: SiteConfig): void {
  const sidebars: Record<LlmsLang, DefaultTheme.SidebarItem[]> = {
    en : (siteConfig.site.themeConfig.sidebar ?? []) as DefaultTheme.SidebarItem[],
    ru : (siteConfig.site.locales.ru?.themeConfig?.sidebar ?? []) as DefaultTheme.SidebarItem[],
  }

  const full: Record<LlmsLang, string[]> = {
    en : [`# ${llmsLabels('en').fullTitle}`, '', `> ${llmsLabels('en').summary}`, ''],
    ru : [`# ${llmsLabels('ru').fullTitle}`, '', `> ${llmsLabels('ru').summary}`, ''],
  }

  const pages = siteConfig.pages.map((page) => siteConfig.rewrites.map[page] ?? page).sort()

  pages.forEach((relativePath) => {
    const markdown = pageMarkdown(relativePath, siteConfig.srcDir)

    if (!markdown) {
      return
    }

    const target = join(siteConfig.outDir, relativePath)

    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, markdown)

    full[pageLang(relativePath)].push('---', '', `Source: ${siteUrl}${cleanPath(relativePath)}`, '', markdown.trim(), '')
  })

  languages.forEach((lang) => {
    const folder = join(siteConfig.outDir, prefix[lang])

    mkdirSync(folder, { recursive: true })
    writeFileSync(join(folder, 'llms.txt'), llmsIndex(sidebars[lang], lang))
    writeFileSync(join(folder, 'llms-full.txt'), full[lang].join('\n'))
  })

  copyFileSync(join(siteConfig.outDir, 'en', 'llms.txt'), join(siteConfig.outDir, 'llms.txt'))
  copyFileSync(join(siteConfig.outDir, 'en', 'llms-full.txt'), join(siteConfig.outDir, 'llms-full.txt'))
}
